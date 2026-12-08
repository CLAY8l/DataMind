from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.llm.ollama_client import OllamaClient
from app.tools.analytics.langchain_tools import create_analytics_tools


class DatasetChatService:
    def __init__(self) -> None:
        self.llm = OllamaClient()

    def chat(
        self,
        dataset_id: str,
        conversation_id: str,
        user_question: str,
        analysis_result: dict[str, Any],
        conversation_history: list[dict[str, str]],
    ) -> dict[str, Any]:
        if not user_question.strip():
            raise ValueError("User question cannot be empty.")
        if not isinstance(analysis_result, dict) or not analysis_result:
            raise ValueError("Dataset analysis results are not available.")

        tools = create_analytics_tools(analysis_result)
        tool_map = {
            available_tool.name: available_tool
            for available_tool in tools
        }
        llm_with_tools = self.llm.llm.bind_tools(tools)

        system_prompt = """
        You are DataMind, an AI data analysis assistant.

        You answer questions about the user's current dataset.

        Rules:
        1. Use the available analytics tools when a question requires
        dataset information or calculations.
        2. Never invent numerical results.
        3. Do not calculate business metrics yourself when a tool
        can provide the result.
        4. Explain tool results clearly and accurately.
        5. If the dataset does not contain the requested information,
        explain the limitation.
        6. Do not claim that an operation was performed unless a tool
        actually performed it.
        """

        messages = [SystemMessage(content=system_prompt)]
        for message in conversation_history:
            if message["role"] == "user":
                messages.append(HumanMessage(content=message["content"]))
            elif message["role"] == "assistant":
                messages.append(AIMessage(content=message["content"]))

        messages.append(HumanMessage(content=user_question))
        tool_results = []

        for _ in range(5):
            response = llm_with_tools.invoke(messages)
            if not response.tool_calls:
                answer = response.content
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("Assistant response cannot be empty.")
                return {
                    "dataset_id": dataset_id,
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "tool_results": tool_results,
                }

            messages.append(response)
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                selected_tool = tool_map.get(tool_name)

                if selected_tool is None:
                    result = f"Unknown tool: {tool_name}"
                else:
                    try:
                        result = selected_tool.invoke(tool_call["args"])
                    except Exception as error:
                        result = f"Tool execution error: {str(error)}"

                tool_results.append({
                    "tool": tool_name,
                    "result": result,
                })
                messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"],
                    )
                )

        raise RuntimeError("Maximum tool execution rounds reached.")
