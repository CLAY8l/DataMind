from datetime import datetime, timezone
import logging
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user_id
from app.database import get_db
from app.models import Conversation
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.message_repository import MessageRepository
from app.services.dataset_chat_service import DatasetChatService

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)

chat_service = DatasetChatService()
logger = logging.getLogger(__name__)

# Request schemas

class CreateConversationRequest(BaseModel):
    dataset_id: str

class ChatRequest(BaseModel):
    dataset_id: str
    message: str = Field(min_length=1)


def _normalize_uuid(value: str) -> str | None:
    try:
        return str(UUID(value))
    except ValueError:
        return None


def _serialize_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _serialize_conversation(conversation: Conversation) -> dict[str, Any]:
    return {
        "conversation_id": conversation.id,
        "dataset_id": conversation.dataset_id,
        "messages": [
            {
                "message_id": message.id,
                "role": message.role,
                "content": message.content,
                "status": message.status,
                "timestamp": _serialize_timestamp(message.created_at),
            }
            for message in sorted(
                conversation.messages,
                key=lambda item: (item.created_at, item.id),
            )
            if message.role in {"user", "assistant"}
        ],
        "created_at": _serialize_timestamp(conversation.created_at),
        "updated_at": _serialize_timestamp(conversation.updated_at),
    }


def _mark_message_failed(
    db: Session,
    owner_id: str,
    conversation_id: str,
    message_id: str,
) -> None:
    try:
        message = MessageRepository(db).update_status(
            owner_id,
            conversation_id,
            message_id,
            "failed",
        )
        if message is None:
            raise RuntimeError("Pending chat message could not be updated.")
        db.commit()
    except Exception as error:
        db.rollback()
        logger.error(
            "Failed to persist failed status for message %s in conversation %s (%s)",
            message_id,
            conversation_id,
            type(error).__name__,
        )


# 1. Create a conversation

@router.post("/")
def create_conversation(
    request: CreateConversationRequest,
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    dataset_id = _normalize_uuid(request.dataset_id)
    if dataset_id is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )
    try:
        dataset = DatasetRepository(db).get_owned(dataset_id, owner_id)
        if dataset is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )

        conversation = ConversationRepository(db).create(
            owner_id,
            dataset_id,
        )
        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )
        db.commit()

        return {
            "conversation_id": conversation.id,
            "dataset_id": conversation.dataset_id,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create conversation.",
        ) from error

# 2. Send a message

@router.post("/{conversation_id}/chat")
def chat(
    conversation_id: str,
    request: ChatRequest,
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    normalized_conversation_id = _normalize_uuid(conversation_id)
    normalized_dataset_id = _normalize_uuid(request.dataset_id)
    if normalized_conversation_id is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )
    if normalized_dataset_id is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )
    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="User question cannot be empty.",
        )

    pending_message_id: str | None = None
    try:
        conversation = ConversationRepository(db).get_owned(
            normalized_conversation_id,
            owner_id,
        )
        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )
        if conversation.dataset_id != normalized_dataset_id:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        dataset = DatasetRepository(db).get_owned(
            normalized_dataset_id,
            owner_id,
        )
        if dataset is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )
        analysis_result = dataset.analysis_result
        if (
            dataset.upload_status != "completed"
            or dataset.analysis_status != "completed"
            or not isinstance(analysis_result, dict)
            or not analysis_result
        ):
            raise HTTPException(
                status_code=400,
                detail="Dataset analysis results are not available.",
            )

        conversation_history = [
            {"role": message.role, "content": message.content}
            for message in MessageRepository(db).list_for_conversation(
                owner_id,
                normalized_conversation_id,
            )
            if message.status == "completed"
            and message.role in {"user", "assistant"}
        ]
        pending_message = MessageRepository(db).create(
            owner_id,
            normalized_conversation_id,
            "user",
            request.message,
            status="pending",
        )
        if pending_message is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )
        pending_message_id = pending_message.id
        db.commit()
        db.close()
    except HTTPException:
        db.rollback()
        raise
    except Exception as error:
        db.rollback()
        if pending_message_id is not None:
            _mark_message_failed(
                db,
                owner_id,
                normalized_conversation_id,
                pending_message_id,
            )
        logger.error(
            "Unable to prepare chat for conversation %s (%s)",
            normalized_conversation_id,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the message.",
        ) from error

    try:
        response = chat_service.chat(
            dataset_id=normalized_dataset_id,
            conversation_id=normalized_conversation_id,
            user_question=request.message,
            analysis_result=analysis_result,
            conversation_history=conversation_history,
        )
    except Exception as error:
        _mark_message_failed(
            db,
            owner_id,
            normalized_conversation_id,
            pending_message_id,
        )
        logger.error(
            "Chat processing failed for conversation %s (%s)",
            normalized_conversation_id,
            type(error).__name__,
        )
        if isinstance(error, ValueError):
            raise HTTPException(
                status_code=400,
                detail=str(error),
            ) from error
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the message."
        ) from error

    try:
        assistant_message = MessageRepository(db).create(
            owner_id,
            normalized_conversation_id,
            "assistant",
            response["answer"],
        )
        if assistant_message is None:
            raise RuntimeError("Assistant response could not be saved.")
        completed_message = MessageRepository(db).update_status(
            owner_id,
            normalized_conversation_id,
            pending_message_id,
            "completed",
        )
        if completed_message is None:
            raise RuntimeError("User message could not be marked completed.")
        db.commit()
    except Exception as error:
        db.rollback()
        _mark_message_failed(
            db,
            owner_id,
            normalized_conversation_id,
            pending_message_id,
        )
        logger.error(
            "Unable to persist chat response for conversation %s (%s)",
            normalized_conversation_id,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the message.",
        ) from error

    return response
# 3. Retrieve a conversation

@router.get("/{conversation_id}")
def get_conversation(
    conversation_id: str,
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    normalized_id = _normalize_uuid(conversation_id)
    if normalized_id is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )
    try:
        conversation = ConversationRepository(db).get_owned(
            normalized_id,
            owner_id,
        )
        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )
        return _serialize_conversation(conversation)

    except HTTPException:
        db.rollback()
        raise
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve conversation.",
        ) from error