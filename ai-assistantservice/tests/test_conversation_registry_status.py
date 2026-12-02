
from app.tools.conversation_registry import ConversationRegistry


def test_get_history_returns_only_completed_messages(tmp_path):

    registry = ConversationRegistry()

    # Use a temporary registry file
    registry.registry_file = tmp_path / "conversation_registry.json"
    registry.registry_file.write_text("{}", encoding="utf-8")

    # Create conversation
    conversation_id = registry.create("test-dataset")

    # Add messages with different statuses
    registry.add_message(
        conversation_id,
        "user",
        "First question",
        status="completed"
    )

    registry.add_message(
        conversation_id,
        "assistant",
        "First answer",
        status="completed"
    )

    registry.add_message(
        conversation_id,
        "user",
        "Second question",
        status="pending"
    )

    registry.add_message(
        conversation_id,
        "user",
        "Third question",
        status="failed"
    )

    # Retrieve history
    history = registry.get_history(conversation_id)

    # Only completed messages should be returned
    assert len(history) == 2
    assert history[0]["content"] == "First question"
    assert history[1]["content"] == "First answer"
