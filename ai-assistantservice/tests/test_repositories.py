import uuid

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Conversation
from app.repositories import (
    ConversationRepository,
    DatasetRepository,
    MessageRepository,
)


_TEST_SCHEMA = (
    """
    CREATE TABLE users (
        id CHAR(32) PRIMARY KEY NOT NULL
    )
    """,
    """
    CREATE TABLE datasets (
        id CHAR(32) PRIMARY KEY NOT NULL,
        user_id CHAR(32) NOT NULL,
        name VARCHAR(255) NOT NULL,
        original_filename VARCHAR(255) NOT NULL,
        file_format VARCHAR(32) NOT NULL,
        file_size BIGINT NOT NULL,
        row_count BIGINT,
        column_count INTEGER,
        description TEXT,
        storage_provider VARCHAR(32) NOT NULL DEFAULT 'minio',
        storage_bucket VARCHAR(63) NOT NULL,
        original_object_key VARCHAR(1024) NOT NULL,
        prepared_object_key VARCHAR(1024),
        processed_object_key VARCHAR(1024),
        upload_status VARCHAR(32) NOT NULL DEFAULT 'pending',
        analysis_status VARCHAR(32) NOT NULL DEFAULT 'pending',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        analysis_result JSON,
        CONSTRAINT ck_datasets_file_size_nonnegative CHECK (file_size >= 0),
        CONSTRAINT ck_datasets_row_count_nonnegative
            CHECK (row_count IS NULL OR row_count >= 0),
        CONSTRAINT ck_datasets_column_count_nonnegative
            CHECK (column_count IS NULL OR column_count >= 0),
        CONSTRAINT ck_datasets_upload_status
            CHECK (upload_status IN ('pending', 'processing', 'completed', 'failed')),
        CONSTRAINT ck_datasets_analysis_status
            CHECK (analysis_status IN ('pending', 'processing', 'completed', 'failed')),
        CONSTRAINT uq_datasets_user_id_id UNIQUE (user_id, id),
        CONSTRAINT fk_datasets_user_id_users
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT
    )
    """,
    """
    CREATE TABLE conversations (
        id CHAR(32) PRIMARY KEY NOT NULL,
        user_id CHAR(32) NOT NULL,
        dataset_id CHAR(32) NOT NULL,
        title VARCHAR(255),
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_conversations_user_id_users
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
        CONSTRAINT fk_conversations_dataset_owner
            FOREIGN KEY (user_id, dataset_id)
            REFERENCES datasets(user_id, id) ON DELETE RESTRICT
    )
    """,
    """
    CREATE TABLE messages (
        id CHAR(32) PRIMARY KEY NOT NULL,
        conversation_id CHAR(32) NOT NULL,
        role VARCHAR(16) NOT NULL,
        content TEXT NOT NULL,
        status VARCHAR(16) NOT NULL DEFAULT 'completed',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT ck_messages_role
            CHECK (role IN ('user', 'assistant', 'system')),
        CONSTRAINT ck_messages_status
            CHECK (status IN ('pending', 'completed', 'failed')),
        CONSTRAINT ck_messages_content_nonempty CHECK (length(content) > 0),
        CONSTRAINT fk_messages_conversation_id_conversations
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE RESTRICT
    )
    """,
)


@pytest.fixture
def session(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'repositories.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    with engine.begin() as connection:
        for statement in _TEST_SCHEMA:
            connection.exec_driver_sql(statement)

    with Session(engine) as db:
        yield db
        db.rollback()
    engine.dispose()


def create_user(session: Session) -> str:
    user_id = str(uuid.uuid4())
    session.execute(
        text("INSERT INTO users (id) VALUES (:id)"),
        {"id": uuid.UUID(user_id).hex},
    )
    session.commit()
    return user_id


def dataset_values(**overrides):
    values = {
        "name": "Sales",
        "original_filename": "sales.csv",
        "file_format": "csv",
        "file_size": 128,
        "storage_bucket": "datamind-datasets",
        "original_object_key": f"original/{uuid.uuid4()}/sales.csv",
    }
    return {**values, **overrides}


def test_dataset_create_and_owner_scoped_read_update_delete(session: Session):
    owner_a = create_user(session)
    owner_b = create_user(session)
    repository = DatasetRepository(session)

    dataset = repository.create(owner_a, dataset_values())
    session.commit()

    assert repository.get_owned(dataset.id, owner_a) is not None
    assert repository.get_owned(dataset.id, owner_b) is None
    assert repository.get_owned(str(uuid.uuid4()), owner_a) is None
    assert repository.update_owned(dataset.id, owner_b, {"name": "stolen"}) is None
    assert repository.delete_owned(dataset.id, owner_b) is False
    assert repository.update_owned(dataset.id, owner_a, {"name": "Updated"}).name == (
        "Updated"
    )


def test_dataset_owner_cannot_be_overridden_by_create_values(session: Session):
    owner_a = create_user(session)
    owner_b = create_user(session)
    repository = DatasetRepository(session)

    with pytest.raises(ValueError, match="ownership"):
        repository.create(
            owner_a,
            {**dataset_values(), "user_id": owner_b},
        )


def test_dataset_delete_is_restricted_when_conversations_exist(session: Session):
    owner_id = create_user(session)
    dataset_repository = DatasetRepository(session)
    conversation_repository = ConversationRepository(session)
    dataset = dataset_repository.create(owner_id, dataset_values())
    session.flush()
    conversation = conversation_repository.create(owner_id, dataset.id)
    session.commit()
    assert conversation is not None

    with pytest.raises(IntegrityError):
        dataset_repository.delete_owned(dataset.id, owner_id)
    session.rollback()

    assert dataset_repository.get_owned(dataset.id, owner_id) is not None


def test_dataset_delete_succeeds_when_owned_and_unreferenced(session: Session):
    owner_id = create_user(session)
    repository = DatasetRepository(session)
    dataset = repository.create(owner_id, dataset_values())
    session.commit()

    assert repository.delete_owned(dataset.id, owner_id) is True
    session.commit()
    assert repository.get_owned(dataset.id, owner_id) is None


def test_conversation_create_and_owner_scoped_operations(session: Session):
    owner_a = create_user(session)
    owner_b = create_user(session)
    datasets = DatasetRepository(session)
    dataset_a = datasets.create(owner_a, dataset_values())
    dataset_b = datasets.create(owner_b, dataset_values(name="Other"))
    session.commit()
    repository = ConversationRepository(session)

    conversation = repository.create(owner_a, dataset_a.id, title="Sales")
    session.commit()
    assert conversation is not None
    assert conversation.user_id == owner_a
    assert repository.get_owned(conversation.id, owner_a) is not None
    assert repository.get_owned(conversation.id, owner_b) is None
    assert repository.get_for_dataset(conversation.id, owner_a, dataset_a.id)
    assert repository.get_for_dataset(conversation.id, owner_a, dataset_b.id) is None
    assert repository.list_for_dataset(owner_a, dataset_a.id) == [conversation]
    assert repository.list_for_dataset(owner_b, dataset_a.id) == []
    assert repository.update_owned(
        conversation.id, owner_b, {"title": "stolen"}
    ) is None
    assert repository.update_owned(
        conversation.id, owner_a, {"title": "Updated"}
    ).title == "Updated"
    assert repository.create(owner_b, dataset_a.id) is None
    assert repository.create(owner_a, str(uuid.uuid4())) is None
    assert repository.get_owned(str(uuid.uuid4()), owner_a) is None


def test_composite_constraint_rejects_conversation_with_another_users_dataset(
    session: Session,
):
    owner_a = create_user(session)
    owner_b = create_user(session)
    datasets = DatasetRepository(session)
    dataset_a = datasets.create(owner_a, dataset_values())
    dataset_b = datasets.create(owner_b, dataset_values(name="Other"))
    session.commit()

    invalid = Conversation(user_id=owner_a, dataset_id=dataset_b.id)
    session.add(invalid)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()

    assert datasets.get_owned(dataset_a.id, owner_a) is not None


def test_message_reads_and_status_updates_are_conversation_owner_scoped(
    session: Session,
):
    owner_a = create_user(session)
    owner_b = create_user(session)
    dataset = DatasetRepository(session).create(owner_a, dataset_values())
    session.flush()
    conversation = ConversationRepository(session).create(owner_a, dataset.id)
    session.commit()
    assert conversation is not None

    repository = MessageRepository(session)
    message = repository.create(
        owner_a,
        conversation.id,
        role="user",
        content="How much revenue?",
        status="pending",
    )
    session.commit()
    assert message is not None

    assert repository.list_for_conversation(owner_a, conversation.id) == [message]
    assert repository.list_for_conversation(owner_b, conversation.id) == []
    assert (
        repository.get_for_conversation(owner_a, conversation.id, message.id)
        is not None
    )
    assert repository.get_for_conversation(owner_b, conversation.id, message.id) is None
    assert repository.update_status(
        owner_b, conversation.id, message.id, "completed"
    ) is None
    assert repository.get_for_conversation(
        owner_a, conversation.id, message.id
    ).status == "pending"

    updated = repository.update_status(
        owner_a, conversation.id, message.id, "completed"
    )
    assert updated is not None
    assert updated.status == "completed"
    failed = repository.update_status(
        owner_a, conversation.id, message.id, "failed"
    )
    assert failed is not None
    assert failed.status == "failed"


def test_message_create_rejects_unowned_conversation(session: Session):
    owner_a = create_user(session)
    owner_b = create_user(session)
    dataset = DatasetRepository(session).create(owner_a, dataset_values())
    session.flush()
    conversation = ConversationRepository(session).create(owner_a, dataset.id)
    session.commit()
    assert conversation is not None

    message = MessageRepository(session).create(
        owner_b,
        conversation.id,
        role="user",
        content="Unauthorized",
    )

    assert message is None
    assert MessageRepository(session).list_for_conversation(
        owner_a, conversation.id
    ) == []


def test_failed_dataset_insert_rolls_back_without_partial_record(session: Session):
    owner_id = create_user(session)
    dataset_id = str(uuid.uuid4())
    repository = DatasetRepository(session)

    with pytest.raises(IntegrityError):
        repository.create(
            owner_id,
            dataset_values(id=dataset_id, file_size=-1),
        )
    session.rollback()

    assert repository.get_owned(dataset_id, owner_id) is None
