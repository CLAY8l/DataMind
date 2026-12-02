
from unittest.mock import MagicMock, patch

import pytest

from app.services.dataset_chat_service import DatasetChatService


def test_user_question_is_saved_when_llm_fails():

    service = DatasetChatService()

    dataset_id = "test-dataset"
    conversation_id = "test-conversation"
    user_question = "Which product generated the highest revenue?"

    # Mock conversation retrieval
    service.get_conversation = MagicMock(return_value={
        "conversation_id": conversation_id,
        "dataset_id": dataset_id,
        "messages": []
    })

    # Mock dataset loading
    service.load_dataset = MagicMock(return_value={
        "analysis_result": {},
        "dataset": None
    })

    # Mock conversation history
    service.conversation_registry.get_history = MagicMock(
        return_value=[]
    )

    # Mock message persistence
    service.conversation_registry.add_message = MagicMock(
        return_value="user_message_id"
    )

    service.conversation_registry.update_message_status = MagicMock()

    # Simulate an LLM failure
    mock_llm = MagicMock()
    mock_llm.invoke.side_effect = RuntimeError("Ollama is unavailable")

    mock_llm_with_tools = MagicMock()
    mock_llm_with_tools.invoke.side_effect = RuntimeError(
        "Ollama is unavailable"
    )

    with patch(
        "app.services.dataset_chat_service.create_analytics_tools",
        return_value=[]
    ):
        service.llm.llm = MagicMock()
        service.llm.llm.bind_tools.return_value = mock_llm_with_tools

        with pytest.raises(RuntimeError, match="Ollama is unavailable"):
            service.chat(
                dataset_id=dataset_id,
                conversation_id=conversation_id,
                user_question=user_question
            )

    # Verify that the user's question was saved as pending
    service.conversation_registry.add_message.assert_called_once_with(
        conversation_id,
        "user",
        user_question,
        status="pending"
    )

    # Verify that the question was marked as failed
    service.conversation_registry.update_message_status.assert_called_once_with(
        conversation_id,
        "user_message_id",
        "failed"
    )

    # Verify that no assistant answer was saved

def test_user_question_is_marked_failed_when_tool_creation_fails():

    service = DatasetChatService()

    dataset_id = "test-dataset"
    conversation_id = "test-conversation"
    user_question = "Which product generated the highest revenue?"

    # Mock conversation retrieval
    service.get_conversation = MagicMock(return_value={
        "conversation_id": conversation_id,
        "dataset_id": dataset_id,
        "messages": []
    })

    # Mock dataset loading
    service.load_dataset = MagicMock(return_value={
        "analysis_result": {},
        "dataset": None
    })

    # Mock conversation history
    service.conversation_registry.get_history = MagicMock(
        return_value=[]
    )

    # Mock message persistence
    service.conversation_registry.add_message = MagicMock(
        return_value="user_message_id"
    )

    service.conversation_registry.update_message_status = MagicMock()

    # Simulate analytics tool creation failure
    with patch(
        "app.services.dataset_chat_service.create_analytics_tools",
        side_effect=RuntimeError("Analytics tools creation failed")
    ):

        with pytest.raises(
            RuntimeError,
            match="Analytics tools creation failed"
        ):
            service.chat(
                dataset_id=dataset_id,
                conversation_id=conversation_id,
                user_question=user_question
            )

    # Verify that the user's question was saved as pending
    service.conversation_registry.add_message.assert_called_once_with(
        conversation_id,
        "user",
        user_question,
        status="pending"
    )

    # Verify that the question was marked as failed
    service.conversation_registry.update_message_status.assert_called_once_with(
        conversation_id,
        "user_message_id",
        "failed"
    )

    # Verify that no assistant answer was saved
    assert service.conversation_registry.add_message.call_count == 1
