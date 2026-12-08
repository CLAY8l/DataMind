from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Conversation, Message


class MessageRepository:
    """Message operations always scope through the owning conversation."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        owner_id: str,
        conversation_id: str,
        role: str,
        content: str,
        status: str = "completed",
    ) -> Message | None:
        conversation = self._owned_conversation(owner_id, conversation_id)
        if conversation is None:
            return None

        message = Message(
            conversation_id=conversation.id,
            role=role,
            content=content,
            status=status,
        )
        timestamp = datetime.now(timezone.utc)
        result = self._session.execute(
            update(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == owner_id,
            )
            .values(updated_at=timestamp)
            .execution_options(synchronize_session="fetch")
        )
        if result.rowcount != 1:
            return None

        self._session.add(message)
        self._session.flush()
        return message

    def list_for_conversation(
        self,
        owner_id: str,
        conversation_id: str,
    ) -> list[Message]:
        statement = (
            select(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == owner_id,
            )
            .order_by(Message.created_at, Message.id)
        )
        return list(self._session.scalars(statement).all())

    def get_for_conversation(
        self,
        owner_id: str,
        conversation_id: str,
        message_id: str,
    ) -> Message | None:
        statement = (
            select(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Message.id == message_id,
                Conversation.id == conversation_id,
                Conversation.user_id == owner_id,
            )
        )
        return self._session.scalar(statement)

    def update_status(
        self,
        owner_id: str,
        conversation_id: str,
        message_id: str,
        status: str,
    ) -> Message | None:
        owned_conversation = select(Conversation.id).where(
            Conversation.id == conversation_id,
            Conversation.user_id == owner_id,
        )
        statement = (
            update(Message)
            .where(
                Message.id == message_id,
                Message.conversation_id.in_(owned_conversation),
            )
            .values(status=status)
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        if result.rowcount != 1:
            return None

        self._session.execute(
            update(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == owner_id,
            )
            .values(updated_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session="fetch")
        )
        return self.get_for_conversation(owner_id, conversation_id, message_id)

    def _owned_conversation(
        self,
        owner_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == owner_id,
        )
        return self._session.scalar(statement)
