
from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import conversations


client = TestClient(app)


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

    def create_conversation(self, dataset_id):
        if dataset_id == "invalid-dataset":
            raise ValueError("Dataset not found")

        return "test-conversation-id"

    def chat(self, dataset_id, conversation_id, user_question):
        if conversation_id == "invalid-conversation":
            raise ValueError("Conversation not found")

        return {
            "dataset_id": dataset_id,
            "conversation_id": conversation_id,
            "answer": f"You asked: {user_question}",
            "tool_results": []
        }

    def get_conversation(self, conversation_id):
        if conversation_id == "invalid-conversation":
            raise ValueError("Conversation not found")

        return {
            "conversation_id": conversation_id,
            "dataset_id": "test-dataset",
            "messages": []
        }


def setup_function():
    conversations.chat_service = FakeChatService()


# 1. Create conversation successfully
def test_create_conversation_success():
    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": "test-dataset"}
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == "test-conversation-id"


# 2. Create conversation with invalid dataset
def test_create_conversation_invalid_dataset():
    response = client.post(
        "/api/v1/conversations/",
        json={"dataset_id": "invalid-dataset"}
    )

    assert response.status_code == 404


# 3. Send chat message successfully
def test_chat_success():
    response = client.post(
        "/api/v1/conversations/test-conversation-id/chat",
        json={
            "dataset_id": "test-dataset",
            "message": "What is the total revenue?"
        }
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "You asked: What is the total revenue?"


# 4. Reject empty message
def test_chat_empty_message():
    response = client.post(
        "/api/v1/conversations/test-conversation-id/chat",
        json={
            "dataset_id": "test-dataset",
            "message": ""
        }
    )

    assert response.status_code == 422


# 5. Chat with invalid conversation
def test_chat_invalid_conversation():
    response = client.post(
        "/api/v1/conversations/invalid-conversation/chat",
        json={
            "dataset_id": "test-dataset",
            "message": "Hello"
        }
    )

    assert response.status_code == 404


# 6. Retrieve conversation successfully
def test_get_conversation_success():
    response = client.get(
        "/api/v1/conversations/test-conversation-id"
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == "test-conversation-id"


# 7. Retrieve invalid conversation
def test_get_conversation_invalid():
    response = client.get(
        "/api/v1/conversations/invalid-conversation"
    )

    assert response.status_code == 404
