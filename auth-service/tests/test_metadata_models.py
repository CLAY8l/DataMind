from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.metadata_models import Conversation, Dataset, Message, ProcessingJob
from app.models import User


@pytest.fixture
def session(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'metadata.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    Base.metadata.drop_all(engine)
    engine.dispose()


def create_user(db: Session) -> User:
    user = User(
        id=str(uuid4()),
        full_name="Metadata Test User",
        email=f"{uuid4()}@example.com",
        password_hash="test-hash",
        created_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()
    return user


def create_dataset(db: Session, owner: User) -> Dataset:
    dataset = Dataset(
        user_id=owner.id,
        name="Sales",
        original_filename="sales.csv",
        file_format="csv",
        file_size=128,
        storage_bucket="datamind-datasets",
        original_object_key=f"original/{uuid4()}/sales.csv",
    )
    db.add(dataset)
    db.flush()
    return dataset


def test_dataset_is_associated_with_owner_and_protects_owner(session: Session):
    owner = create_user(session)
    dataset = create_dataset(session, owner)
    session.commit()

    stored = session.scalar(select(Dataset).where(Dataset.id == dataset.id))
    assert stored is not None
    assert stored.owner.id == owner.id
    assert stored.user_id == owner.id
    assert stored.upload_status == "pending"
    assert stored.analysis_status == "pending"

    session.delete(owner)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_analysis_result_uses_jsonb_and_round_trips_as_json(session: Session):
    owner = create_user(session)
    analysis_result = {
        "dataset_profile": {
            "dataset_overview": {"total_rows": 12, "total_columns": 2}
        },
        "recommended_kpis": [{"id": "total_revenue", "priority": "high"}],
    }
    dataset = create_dataset(session, owner)
    dataset.analysis_result = analysis_result
    session.commit()

    column_type = Dataset.__table__.c.analysis_result.type
    assert isinstance(column_type, JSONB)
    assert column_type.compile(dialect=postgresql.dialect()) == "JSONB"

    stored = session.get(Dataset, dataset.id)
    assert stored is not None
    assert stored.analysis_result == analysis_result


def test_conversation_messages_and_dataset_owner_constraint(session: Session):
    owner = create_user(session)
    another_user = create_user(session)
    dataset = create_dataset(session, owner)
    conversation = Conversation(
        user_id=owner.id,
        dataset_id=dataset.id,
        title="Sales questions",
    )
    session.add(conversation)
    session.flush()

    message = Message(
        conversation_id=conversation.id,
        role="user",
        content="What is the total revenue?",
        status="pending",
    )
    session.add(message)
    session.commit()

    loaded = session.get(Conversation, conversation.id)
    assert loaded is not None
    assert loaded.owner.id == owner.id
    assert loaded.dataset.id == dataset.id
    assert loaded.messages[0].content == message.content
    assert loaded.messages[0].status == "pending"

    mismatched_conversation = Conversation(
        user_id=another_user.id,
        dataset_id=dataset.id,
    )
    session.add(mismatched_conversation)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


@pytest.mark.parametrize("service_name", ["ETL", "BI"])
def test_processing_jobs_and_explicit_status_updates(
    session: Session, service_name: str
):
    owner = create_user(session)
    dataset = create_dataset(session, owner)
    job = ProcessingJob(dataset_id=dataset.id, service_name=service_name)
    session.add(job)
    session.flush()
    assert job.status == "pending"

    started_at = datetime.now(timezone.utc)
    job.status = "processing"
    job.started_at = started_at
    session.flush()
    assert job.status == "processing"
    assert job.started_at is not None

    job.status = "completed"
    job.completed_at = datetime.now(timezone.utc)
    session.commit()

    stored = session.get(ProcessingJob, job.id)
    assert stored is not None
    assert stored.service_name == service_name
    assert stored.status == "completed"
    assert stored.completed_at is not None


def test_metadata_check_constraints_reject_invalid_values(session: Session):
    owner = create_user(session)
    dataset = create_dataset(session, owner)
    session.add(
        ProcessingJob(dataset_id=dataset.id, service_name="AI", status="completed")
    )
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()

