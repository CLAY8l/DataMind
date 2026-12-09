from unittest.mock import MagicMock, patch

import pytest

from app.services.dataset_chat_service import DatasetChatService


ANALYSIS_RESULT = {"dataset_profile": {"dataset_overview": {"total_rows": 1}}}


def test_llm_failure_propagates_to_api_layer():
    service = DatasetChatService()
    llm_with_tools = MagicMock()
    llm_with_tools.invoke.side_effect = RuntimeError("Ollama is unavailable")
    service.llm.llm = MagicMock()
    service.llm.llm.bind_tools.return_value = llm_with_tools

    with patch(
        "app.services.dataset_chat_service.create_analytics_tools",
        return_value=[],
    ):
        with pytest.raises(RuntimeError, match="Ollama is unavailable"):
            service.chat(
                dataset_id="dataset-id",
                conversation_id="conversation-id",
                user_question="Which product generated the highest revenue?",
                analysis_result=ANALYSIS_RESULT,
                conversation_history=[],
            )


def test_tool_creation_failure_propagates_to_api_layer():
    service = DatasetChatService()

    with patch(
        "app.services.dataset_chat_service.create_analytics_tools",
        side_effect=RuntimeError("Analytics tools creation failed"),
    ):
        with pytest.raises(
            RuntimeError,
            match="Analytics tools creation failed",
        ):
            service.chat(
                dataset_id="dataset-id",
                conversation_id="conversation-id",
                user_question="Which product generated the highest revenue?",
                analysis_result=ANALYSIS_RESULT,
                conversation_history=[],
            )


def test_chat_preserves_history_tool_execution_and_response_contract():
    service = DatasetChatService()
    tool = MagicMock()
    tool.name = "get_total_revenue_tool"
    tool.invoke.return_value = "Total revenue: 42"
    tool_call_response = MagicMock()
    tool_call_response.tool_calls = [
        {
            "name": tool.name,
            "args": {},
            "id": "tool-call-1",
        }
    ]
    final_response = MagicMock()
    final_response.tool_calls = []
    final_response.content = "Total revenue was 42."
    llm_with_tools = MagicMock()
    llm_with_tools.invoke.side_effect = [tool_call_response, final_response]
    service.llm.llm = MagicMock()
    service.llm.llm.bind_tools.return_value = llm_with_tools
    history = [
        {"role": "user", "content": "What was last month's revenue?"},
        {"role": "assistant", "content": "It was 38."},
    ]

    with patch(
        "app.services.dataset_chat_service.create_analytics_tools",
        return_value=[tool],
    ):
        result = service.chat(
            dataset_id="dataset-id",
            conversation_id="conversation-id",
            user_question="What is the total revenue?",
            analysis_result=ANALYSIS_RESULT,
            conversation_history=history,
        )

    assert result == {
        "dataset_id": "dataset-id",
        "conversation_id": "conversation-id",
        "answer": "Total revenue was 42.",
        "tool_results": [
            {"tool": "get_total_revenue_tool", "result": "Total revenue: 42"}
        ],
    }
    tool.invoke.assert_called_once_with({})
    first_messages = llm_with_tools.invoke.call_args_list[0].args[0]
    assert first_messages[1].content == history[0]["content"]
    assert first_messages[2].content == history[1]["content"]


def test_missing_analysis_metadata_is_rejected_without_fallback():
    service = DatasetChatService()

    with pytest.raises(ValueError, match="Dataset analysis results"):
        service.chat(
            dataset_id="dataset-id",
            conversation_id="conversation-id",
            user_question="Question",
            analysis_result={},
            conversation_history=[],
        )
