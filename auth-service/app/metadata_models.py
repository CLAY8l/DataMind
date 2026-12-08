from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Dataset(Base):
    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint("file_size >= 0", name="ck_datasets_file_size_nonnegative"),
        CheckConstraint(
            "row_count IS NULL OR row_count >= 0",
            name="ck_datasets_row_count_nonnegative",
        ),
        CheckConstraint(
            "column_count IS NULL OR column_count >= 0",
            name="ck_datasets_column_count_nonnegative",
        ),
        CheckConstraint(
            "upload_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_datasets_upload_status",
        ),
        CheckConstraint(
            "analysis_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_datasets_analysis_status",
        ),
        UniqueConstraint("user_id", "id", name="uq_datasets_user_id_id"),
        Index("ix_datasets_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey(
            "users.id", name="fk_datasets_user_id_users", ondelete="RESTRICT"
        ),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(32), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    row_count: Mapped[int | None] = mapped_column(BigInteger)
    column_count: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    storage_provider: Mapped[str] = mapped_column(
        String(32), nullable=False, default="minio", server_default="minio"
    )
    storage_bucket: Mapped[str] = mapped_column(String(63), nullable=False)
    original_object_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    prepared_object_key: Mapped[str | None] = mapped_column(String(1024))
    processed_object_key: Mapped[str | None] = mapped_column(String(1024))
    analysis_result: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"), nullable=True
    )
    upload_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", server_default="pending"
    )
    analysis_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", server_default="pending"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
        server_default=func.now(),
    )

    owner: Mapped[User] = relationship(foreign_keys=[user_id])
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="dataset", foreign_keys="Conversation.dataset_id"
    )
    processing_jobs: Mapped[list["ProcessingJob"]] = relationship(
        back_populates="dataset"
    )


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "dataset_id"],
            ["datasets.user_id", "datasets.id"],
            name="fk_conversations_dataset_owner",
            ondelete="RESTRICT",
        ),
        Index("ix_conversations_user_id", "user_id"),
        Index("ix_conversations_dataset_id", "dataset_id"),
    )

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey(
            "users.id", name="fk_conversations_user_id_users", ondelete="RESTRICT"
        ),
        nullable=False,
    )
    dataset_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
        server_default=func.now(),
    )

    owner: Mapped[User] = relationship(foreign_keys=[user_id])
    dataset: Mapped[Dataset] = relationship(
        back_populates="conversations", foreign_keys=[dataset_id]
    )
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant', 'system')", name="ck_messages_role"
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="ck_messages_status",
        ),
        CheckConstraint("length(content) > 0", name="ck_messages_content_nonempty"),
        Index("ix_messages_conversation_id", "conversation_id"),
    )

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    conversation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey(
            "conversations.id",
            name="fk_messages_conversation_id_conversations",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="completed", server_default="completed"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (
        CheckConstraint(
            "service_name IN ('ETL', 'BI')", name="ck_processing_jobs_service_name"
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_processing_jobs_status",
        ),
        Index("ix_processing_jobs_dataset_id", "dataset_id"),
        Index("ix_processing_jobs_service_status", "service_name", "status"),
    )

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    dataset_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey(
            "datasets.id",
            name="fk_processing_jobs_dataset_id_datasets",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    service_name: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
        server_default=func.now(),
    )

    dataset: Mapped[Dataset] = relationship(back_populates="processing_jobs")
