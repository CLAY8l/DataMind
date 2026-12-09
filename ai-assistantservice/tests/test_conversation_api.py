
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import conversations
from app.api.dependencies.auth import get_current_user_id
from app.database import get_db
from app.models import Base, Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.message_repository import MessageRepository


client = TestClient(app)
OWNER_ID = "c9f49e26-8c31-4ca4-a4f6-f4ea2bb21916"
OTHER_OWNER_ID = "f1b833ae-918a-4a47-9c60-276e22cf7831"
DATASET_ID = "bda7dfcb-5f6d-475f-b81e-d8a96eb78b42"
MISMATCH_DATASET_ID = "53cf44e5-4db4-4bfe-a0ad-f08bf461c03a"
INCOMPLETE_DATASET_ID = "ac6ef373-122c-4970-8ca1-f97786c6a9b0"


def test_frontend_origin_is_allowed_by_cors():
    response = client.options(
        "/api/v1/conversations/",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )


# Mock chat service
class FakeChatService:
    def __init__(self, engine, sessions, current_owner):
        self.engine = engine
        self.sessions = sessions
        self.current_owner = current_owner
        self.failure = None
        self.call = None
        self.pending_message_seen = False

    def chat(
        self,
        dataset_id,
        conversation_id,
        user_question,
        analysis_result,
        conversation_history,
    ):
        assert not self.sessions[-1].in_transaction()
        self.call = {
            "dataset_id": dataset_id,
            "conversation_id": conversation_id,
            "user_question": user_question,
            "analysis_result": analysis_result,
            "conversation_history": conversation_history,
        }
        with Session(self.engine) as db:
            messages = MessageRepository(db).list_for_conversation(
                self.current_owner["id"],
                conversation_id,
            )
            self.pending_message_seen = any(
                message.role == "user"
                and message.content == user_question
                and message.status == "pending"
                for message in messages
            )
        if self.failure is not None:
            raise self.failure
        return {
            "dataset_id": dataset_id,
            "conversation_id": conversation_id,
            "answer": f"You asked: {user_question}",
            "tool_results": []
        }


@pytest.fixture(autouse=True)
def route_dependencies(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'conversations.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        users = Base.metadata.tables["users"]
        db.execute(users.insert(), [{"id": OWNER_ID}, {"id": OTHER_OWNER_ID}])
        for dataset_id in (
            DATASET_ID,
            MISMATCH_DATASET_ID,
            INCOMPLETE_DATASET_ID,
        ):
            DatasetRepository(db).create(
                OWNER_ID,
                {
                    "id": dataset_id,
                    "name": "Orders",
                    "original_filename": "orders.csv",
                    "file_format": "csv",
                    "file_size": 24,
                    "storage_bucket": "datamind-datasets",
                    "original_object_key": f"original/{dataset_id}/original.csv",
                    "upload_status": "completed",
                    "analysis_status": (
                        "processing"
                        if dataset_id == INCOMPLETE_DATASET_ID
                        else "completed"
                    ),
                    "analysis_result": (
                        None
                        if dataset_id == INCOMPLETE_DATASET_ID
                        else {"dataset_profile": {"rows": 1}}
                    ),
                },
            )
        seeded_conversation = ConversationRepository(db).create(
            OWNER_ID,
            DATASET_ID,
        )
        seeded_conversation_id = seeded_conversation.id
        incomplete_conversation = ConversationRepository(db).create(
            OWNER_ID,
            INCOMPLETE_DATASET_ID,
        )
        incomplete_conversation_id = incomplete_conversation.id
        db.add(
            Message(
                conversation_id=seeded_conversation_id,
                role="user",
                content="Check total revenue",
                status="completed",
                created_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
            )
        )
        db.add(
            Message(
                conversation_id=seeded_conversation_id,
                role="user",
                content="This question is still pending",
                status="pending",
                created_at=datetime(2025, 1, 2, tzinfo=timezone.utc),
            )
        )
        db.add(
            Message(
                conversation_id=seeded_conversation_id,
                role="user",
                content="This question failed",
                status="failed",
                created_at=datetime(2025, 1, 3, tzinfo=timezone.utc),
            )
        )
        db.commit()

    current_owner = {"id": OWNER_ID}
    commit_state = {"fail": False}
    sessions = []

    def current_user_id():
        return current_owner["id"]

    def request_session():
        with Session(engine) as db:
            sessions.append(db)
            original_commit = db.commit

            def commit():
                if commit_state["fail"]:
                    raise RuntimeError("database commit failed")
                original_commit()

            db.commit = commit
            yield db

    previous_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_current_user_id] = current_user_id
    app.dependency_overrides[get_db] = request_session
    fake_chat_service = FakeChatService(engine, sessions, current_owner)
    conversations.chat_service = fake_chat_service

    try:
        yield {
            "engine": engine,
            "current_owner": current_owner,
            "commit_state": commit_state,
            "conversation_id": seeded_conversation_id,
            "incomplete_conversation_id": incomplete_conversation_id,
            "chat_service": fake_chat_service,
        }
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        engine.dispose()


# 1. Create conversation successfully
def test_create_conversation_success(route_dependencies):
    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": DATASET_ID}
    )

    assert response.status_code == 200
    assert response.json()["dataset_id"] == DATASET_ID
    assert set(response.json()) == {"conversation_id", "dataset_id"}
    with Session(route_dependencies["engine"]) as db:
        created = ConversationRepository(db).get_owned(
            response.json()["conversation_id"],
            OWNER_ID,
        )
        assert created is not None
        assert created.dataset_id == DATASET_ID
        assert created.user_id == OWNER_ID


# 2. Create conversation with invalid dataset
def test_create_conversation_invalid_dataset():
    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": "invalid-dataset"}
    )

    assert response.status_code == 404


def test_user_cannot_create_conversation_for_another_users_dataset(
    route_dependencies,
):
    route_dependencies["current_owner"]["id"] = OTHER_OWNER_ID

    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": DATASET_ID},
    )

    assert response.status_code == 404


# 3. Send chat message successfully
def test_chat_success(route_dependencies):
    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "What is the total revenue?"
        }
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "You asked: What is the total revenue?"
    assert set(response.json()) == {
        "dataset_id",
        "conversation_id",
        "answer",
        "tool_results",
    }
    assert route_dependencies["chat_service"].pending_message_seen
    assert route_dependencies["chat_service"].call["analysis_result"] == {
        "dataset_profile": {"rows": 1}
    }
    assert route_dependencies["chat_service"].call["conversation_history"] == [
        {"role": "user", "content": "Check total revenue"}
    ]

    with Session(route_dependencies["engine"]) as db:
        messages = MessageRepository(db).list_for_conversation(
            OWNER_ID,
            route_dependencies["conversation_id"],
        )
    saved_question = next(
        message
        for message in messages
        if message.content == "What is the total revenue?"
    )
    assert saved_question.status == "completed"
    saved_answer = next(
        message
        for message in messages
        if message.content == "You asked: What is the total revenue?"
    )
    assert saved_answer.role == "assistant"
    assert saved_answer.status == "completed"
    assert not any(
        message.status == "pending"
        for message in messages
        if message.content == "What is the total revenue?"
    )
    assert sum(message.status == "failed" for message in messages) == 1


# 4. Reject empty message
def test_chat_empty_message():
    response = client.post(
        "/api/v1/conversations/invalid-conversation/chat",
        json={
            "dataset_id": "test-dataset",
            "message": ""
        }
    )

    assert response.status_code == 422


# 5. Chat with invalid conversation
def test_chat_invalid_conversation():
    response = client.post(
        f"/api/v1/conversations/{uuid4()}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "Hello"
        }
    )

    assert response.status_code == 404


def test_chat_rejects_dataset_mismatch(route_dependencies):
    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": MISMATCH_DATASET_ID,
            "message": "What is the total revenue?",
        },
    )

    assert response.status_code == 404
    assert route_dependencies["chat_service"].call is None


def test_chat_rejects_another_owners_conversation(route_dependencies):
    route_dependencies["current_owner"]["id"] = OTHER_OWNER_ID

    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "Do not disclose this conversation",
        },
    )

    assert response.status_code == 404
    assert route_dependencies["chat_service"].call is None


def test_chat_rejects_incomplete_dataset_analysis(route_dependencies):
    response = client.post(
        f"/api/v1/conversations/{route_dependencies['incomplete_conversation_id']}/chat",
        json={
            "dataset_id": INCOMPLETE_DATASET_ID,
            "message": "This dataset is not ready",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Dataset analysis results are not available."
    )
    assert route_dependencies["chat_service"].call is None


def test_agent_failure_marks_pending_message_failed(route_dependencies):
    route_dependencies["chat_service"].failure = RuntimeError(
        "Ollama is unavailable"
    )

    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "Will fail",
        },
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "An error occurred while processing the message."
    )
    with Session(route_dependencies["engine"]) as db:
        messages = MessageRepository(db).list_for_conversation(
            OWNER_ID,
            route_dependencies["conversation_id"],
        )
    failed = next(message for message in messages if message.content == "Will fail")
    assert failed.status == "failed"
    assert not any(
        message.role == "assistant" and message.content == "You asked: Will fail"
        for message in messages
    )


def test_success_persistence_is_atomic_when_completion_update_fails(
    route_dependencies, monkeypatch
):
    original_update_status = MessageRepository.update_status

    def fail_completion(self, owner_id, conversation_id, message_id, status):
        if status == "completed":
            raise RuntimeError("completion update failed")
        return original_update_status(
            self,
            owner_id,
            conversation_id,
            message_id,
            status,
        )

    monkeypatch.setattr(MessageRepository, "update_status", fail_completion)

    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "Atomic save test",
        },
    )

    assert response.status_code == 500
    with Session(route_dependencies["engine"]) as db:
        messages = MessageRepository(db).list_for_conversation(
            OWNER_ID,
            route_dependencies["conversation_id"],
        )
    user_message = next(
        message for message in messages if message.content == "Atomic save test"
    )
    assert user_message.status == "failed"
    assert not any(
        message.role == "assistant" and message.content == "You asked: Atomic save test"
        for message in messages
    )


def test_failure_to_mark_failed_does_not_hide_agent_error(
    route_dependencies, monkeypatch, caplog
):
    route_dependencies["chat_service"].failure = RuntimeError(
        "original agent failure"
    )
    original_update_status = MessageRepository.update_status

    def fail_failed_status(self, owner_id, conversation_id, message_id, status):
        if status == "failed":
            raise RuntimeError("failed-status persistence error")
        return original_update_status(
            self,
            owner_id,
            conversation_id,
            message_id,
            status,
        )

    monkeypatch.setattr(MessageRepository, "update_status", fail_failed_status)

    response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={
            "dataset_id": DATASET_ID,
            "message": "Failure status test",
        },
    )

    assert response.status_code == 500
    assert "Chat processing failed for conversation" in caplog.text
    assert "Failed to persist failed status for message" in caplog.text
    assert "RuntimeError" in caplog.text


# 6. Retrieve conversation successfully
def test_get_conversation_success(route_dependencies):
    response = client.get(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}"
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == route_dependencies["conversation_id"]
    assert response.json()["dataset_id"] == DATASET_ID
    body = response.json()
    assert set(body) == {
        "conversation_id",
        "dataset_id",
        "messages",
        "created_at",
        "updated_at",
    }
    assert body["messages"][0]["role"] == "user"
    assert set(body["messages"][0]) == {
        "message_id",
        "role",
        "content",
        "status",
        "timestamp",
    }
    assert body["messages"][0]["content"] == "Check total revenue"
    assert body["messages"][0]["status"] == "completed"
    assert body["messages"][0]["timestamp"].endswith("+00:00")
    assert body["created_at"].endswith("+00:00")
    assert body["updated_at"].endswith("+00:00")


# 7. Retrieve invalid conversation
def test_get_conversation_invalid():
    response = client.get(
        f"/api/v1/conversations/{uuid4()}"
    )

    assert response.status_code == 404


def test_another_user_cannot_retrieve_conversation(route_dependencies):
    route_dependencies["current_owner"]["id"] = OTHER_OWNER_ID

    response = client.get(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}"
    )

    assert response.status_code == 404


def test_missing_authentication_is_rejected(route_dependencies):
    app.dependency_overrides.pop(get_current_user_id)

    retrieve_response = client.get(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}"
    )
    create_response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": DATASET_ID},
    )
    chat_response = client.post(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}/chat",
        json={"dataset_id": DATASET_ID, "message": "Hello"},
    )

    assert retrieve_response.status_code == 401
    assert create_response.status_code == 401
    assert chat_response.status_code == 401


def test_database_commit_failure_rolls_back_and_hides_internal_error(
    route_dependencies,
):
    route_dependencies["commit_state"]["fail"] = True

    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": DATASET_ID},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Unable to create conversation."
    assert "database commit failed" not in response.json()["detail"]
    with Session(route_dependencies["engine"]) as db:
        conversations_for_dataset = ConversationRepository(db).list_for_dataset(
            OWNER_ID,
            DATASET_ID,
        )
        assert len(conversations_for_dataset) == 1


def test_database_read_error_returns_generic_server_error(
    route_dependencies, monkeypatch
):
    def fail_read(*_args, **_kwargs):
        raise RuntimeError("sensitive database details")

    monkeypatch.setattr(ConversationRepository, "get_owned", fail_read)

    response = client.get(
        f"/api/v1/conversations/{route_dependencies['conversation_id']}"
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Unable to retrieve conversation."
    assert "sensitive database details" not in response.json()["detail"]
