from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import configure_mappers

from app.models import Base, Conversation, Dataset, Message


def _compiled_types(table):
    return {
        column.name: column.type.compile(dialect=postgresql.dialect())
        for column in table.columns
    }


def _foreign_keys(table):
    return {
        constraint.name: (
            tuple(constraint.column_keys),
            tuple(element.target_fullname for element in constraint.elements),
            constraint.ondelete,
        )
        for constraint in table.foreign_key_constraints
    }


def test_metadata_includes_only_required_users_foreign_key_reference():
    assert set(Base.metadata.tables) == {
        "users",
        "datasets",
        "conversations",
        "messages",
    }
    assert tuple(Base.metadata.tables["users"].columns.keys()) == ("id",)


def test_dataset_columns_types_and_nullability_match_auth_schema():
    table = Base.metadata.tables["datasets"]

    assert _compiled_types(table) == {
        "id": "UUID",
        "user_id": "UUID",
        "name": "VARCHAR(255)",
        "original_filename": "VARCHAR(255)",
        "file_format": "VARCHAR(32)",
        "file_size": "BIGINT",
        "row_count": "BIGINT",
        "column_count": "INTEGER",
        "description": "TEXT",
        "storage_provider": "VARCHAR(32)",
        "storage_bucket": "VARCHAR(63)",
        "original_object_key": "VARCHAR(1024)",
        "prepared_object_key": "VARCHAR(1024)",
        "processed_object_key": "VARCHAR(1024)",
        "upload_status": "VARCHAR(32)",
        "analysis_status": "VARCHAR(32)",
        "created_at": "TIMESTAMP WITH TIME ZONE",
        "updated_at": "TIMESTAMP WITH TIME ZONE",
        "analysis_result": "JSONB",
    }
    assert {
        column.name for column in table.columns if column.nullable
    } == {
        "row_count",
        "column_count",
        "description",
        "prepared_object_key",
        "processed_object_key",
        "analysis_result",
    }
    assert tuple(table.primary_key.columns.keys()) == ("id",)
    assert _foreign_keys(table) == {
        "fk_datasets_user_id_users": (
            ("user_id",),
            ("users.id",),
            "RESTRICT",
        )
    }


def test_conversation_columns_and_composite_owner_foreign_key():
    table = Base.metadata.tables["conversations"]

    assert _compiled_types(table) == {
        "id": "UUID",
        "user_id": "UUID",
        "dataset_id": "UUID",
        "title": "VARCHAR(255)",
        "created_at": "TIMESTAMP WITH TIME ZONE",
        "updated_at": "TIMESTAMP WITH TIME ZONE",
    }
    assert {column.name for column in table.columns if column.nullable} == {"title"}
    assert tuple(table.primary_key.columns.keys()) == ("id",)
    assert _foreign_keys(table) == {
        "fk_conversations_user_id_users": (
            ("user_id",),
            ("users.id",),
            "RESTRICT",
        ),
        "fk_conversations_dataset_owner": (
            ("user_id", "dataset_id"),
            ("datasets.user_id", "datasets.id"),
            "RESTRICT",
        ),
    }


def test_message_columns_and_conversation_foreign_key():
    table = Base.metadata.tables["messages"]

    assert _compiled_types(table) == {
        "id": "UUID",
        "conversation_id": "UUID",
        "role": "VARCHAR(16)",
        "content": "TEXT",
        "status": "VARCHAR(16)",
        "created_at": "TIMESTAMP WITH TIME ZONE",
    }
    assert not any(column.nullable for column in table.columns)
    assert tuple(table.primary_key.columns.keys()) == ("id",)
    assert _foreign_keys(table) == {
        "fk_messages_conversation_id_conversations": (
            ("conversation_id",),
            ("conversations.id",),
            "RESTRICT",
        )
    }


def test_indexes_unique_constraints_and_checks_match_auth_schema():
    expected_indexes = {
        "datasets": {"ix_datasets_user_id": ("user_id",)},
        "conversations": {
            "ix_conversations_user_id": ("user_id",),
            "ix_conversations_dataset_id": ("dataset_id",),
        },
        "messages": {"ix_messages_conversation_id": ("conversation_id",)},
    }
    for table_name, indexes in expected_indexes.items():
        table = Base.metadata.tables[table_name]
        assert {
            index.name: tuple(column.name for column in index.columns)
            for index in table.indexes
        } == indexes

    dataset_uniques = {
        constraint.name: tuple(column.name for column in constraint.columns)
        for constraint in Base.metadata.tables["datasets"].constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert dataset_uniques == {
        "uq_datasets_user_id_id": ("user_id", "id"),
    }

    expected_checks = {
        "datasets": {
            "ck_datasets_file_size_nonnegative": "file_size >= 0",
            "ck_datasets_row_count_nonnegative": (
                "row_count IS NULL OR row_count >= 0"
            ),
            "ck_datasets_column_count_nonnegative": (
                "column_count IS NULL OR column_count >= 0"
            ),
            "ck_datasets_upload_status": (
                "upload_status IN ('pending', 'processing', 'completed', 'failed')"
            ),
            "ck_datasets_analysis_status": (
                "analysis_status IN ('pending', 'processing', 'completed', 'failed')"
            ),
        },
        "messages": {
            "ck_messages_role": "role IN ('user', 'assistant', 'system')",
            "ck_messages_status": "status IN ('pending', 'completed', 'failed')",
            "ck_messages_content_nonempty": "length(content) > 0",
        },
    }
    for table_name, expected in expected_checks.items():
        checks = {
            constraint.name: str(constraint.sqltext)
            for constraint in Base.metadata.tables[table_name].constraints
            if isinstance(constraint, CheckConstraint)
        }
        assert checks == expected


def test_analysis_result_uses_postgresql_jsonb():
    column_type = Base.metadata.tables["datasets"].c.analysis_result.type

    assert isinstance(column_type, JSONB)
    assert column_type.compile(dialect=postgresql.dialect()) == "JSONB"


def test_defaults_and_timestamp_update_behavior_match_auth_schema():
    dataset = Base.metadata.tables["datasets"]
    conversation = Base.metadata.tables["conversations"]
    message = Base.metadata.tables["messages"]

    for table in (dataset, conversation, message):
        assert table.c.id.default.is_callable
        assert table.c.created_at.default.is_callable
        assert str(table.c.created_at.server_default.arg) == "now()"

    assert dataset.c.storage_provider.default.arg == "minio"
    assert str(dataset.c.storage_provider.server_default.arg) == "minio"
    assert dataset.c.upload_status.default.arg == "pending"
    assert str(dataset.c.upload_status.server_default.arg) == "pending"
    assert dataset.c.analysis_status.default.arg == "pending"
    assert str(dataset.c.analysis_status.server_default.arg) == "pending"
    assert dataset.c.updated_at.onupdate.is_callable
    assert str(dataset.c.updated_at.server_default.arg) == "now()"
    assert conversation.c.updated_at.onupdate.is_callable
    assert str(conversation.c.updated_at.server_default.arg) == "now()"
    assert message.c.status.default.arg == "completed"
    assert str(message.c.status.server_default.arg) == "completed"


def test_dataset_conversation_and_message_relationships_are_mapped():
    configure_mappers()

    assert Dataset.conversations.property.back_populates == "dataset"
    assert Conversation.dataset.property.back_populates == "conversations"
    assert Conversation.messages.property.back_populates == "conversation"
    assert Message.conversation.property.back_populates == "messages"
