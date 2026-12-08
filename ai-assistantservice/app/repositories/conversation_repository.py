from collections.abc import Mapping
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Conversation
from app.repositories.dataset_repository import DatasetRepository


class ConversationRepository:
    """Owner-scoped conversation operations; callers own the transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        owner_id: str,
        dataset_id: str,
        title: str | None = None,
    ) -> Conversation | None:
        dataset = DatasetRepository(self._session).get_owned(dataset_id, owner_id)
        if dataset is None:
            return None

        conversation = Conversation(
            user_id=owner_id,
            dataset_id=dataset.id,
            title=title,
        )
        self._session.add(conversation)
        self._session.flush()
        return conversation

    def get_owned(
        self,
        conversation_id: str,
        owner_id: str,
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == owner_id,
        )
        return self._session.scalar(statement)

    def get_for_dataset(
        self,
        conversation_id: str,
        owner_id: str,
        dataset_id: str,
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == owner_id,
            Conversation.dataset_id == dataset_id,
        )
        return self._session.scalar(statement)

    def list_for_dataset(
        self,
        owner_id: str,
        dataset_id: str,
    ) -> list[Conversation]:
        statement = (
            select(Conversation)
            .where(
                Conversation.user_id == owner_id,
                Conversation.dataset_id == dataset_id,
            )
            .order_by(Conversation.created_at, Conversation.id)
        )
        return list(self._session.scalars(statement).all())

    def update_owned(
        self,
        conversation_id: str,
        owner_id: str,
        values: Mapping[str, object],
    ) -> Conversation | None:
        unsupported_fields = set(values) - {"title"}
        if unsupported_fields:
            raise ValueError(
                "Only conversation title can be updated."
            )

        if not values:
            return self.get_owned(conversation_id, owner_id)

        statement = (
            update(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == owner_id,
            )
            .values(**dict(values), updated_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        if result.rowcount != 1:
            return None
        return self.get_owned(conversation_id, owner_id)
