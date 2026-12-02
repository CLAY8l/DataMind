from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

from app.services.dataset_chat_service import DatasetChatService

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)

chat_service = DatasetChatService()

# Request schemas

class CreateConversationRequest(BaseModel):
    dataset_id: str

class ChatRequest(BaseModel):
    dataset_id: str
    message: str = Field(min_length=1)

# 1. Create a conversation

@router.post("/")
def create_conversation(request: CreateConversationRequest):

    try:
        conversation_id = chat_service.create_conversation(
            request.dataset_id
        )

        return {
            "conversation_id": conversation_id,
            "dataset_id": request.dataset_id
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

# 2. Send a message

@router.post("/{conversation_id}/chat")
def chat(
    conversation_id: str,
    request: ChatRequest
):

    try:
        response = chat_service.chat(
            dataset_id=request.dataset_id,
            conversation_id=conversation_id,
            user_question=request.message
        )

        return response

    except ValueError as error:
        message = str(error)

        status_code = (
            404 if "not found" in message.lower()
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the message."
        ) from error

# 3. Retrieve a conversation

@router.get("/{conversation_id}")
def get_conversation(conversation_id: str):

    try:
        return chat_service.get_conversation(conversation_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error