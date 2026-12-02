
from typing import Any
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    ToolMessage
)

from app.llm.ollama_client import OllamaClient
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_registry import DatasetRegistry
from app.tools.analytics.langchain_tools import create_analytics_tools
from app.prompts.chat_prompts import QUESTION_CLASSIFICATION_PROMPT
from app.tools.conversation_registry import ConversationRegistry

class DatasetChatService:

    def __init__(self):
        self.llm = OllamaClient()
        self.dataset_loader = DatasetLoader()
        self.dataset_registry = DatasetRegistry()
        self.conversation_registry = ConversationRegistry()

    def load_dataset(self, dataset_id: str) -> dict[str, Any]:
        """Retrieve an existing dataset and load it into a DataFrame."""

        dataset_info = self.dataset_registry.get(dataset_id)

        if dataset_info is None:
            raise ValueError(f"Dataset not found: {dataset_id}")

        file_path = dataset_info.get("file_path")

        if not file_path:
            raise ValueError(
                f"No file path found for dataset: {dataset_id}"
            )

        df = self.dataset_loader.load(file_path)

        return {
            "dataset_id": dataset_id,
            "dataset_description": dataset_info.get(
                "dataset_description", ""
            ),
            "analysis_result": dataset_info.get(
                "analysis_result", {}
            ),
            "dataset": df
        }

    def understand_question(self, user_question: str) -> dict[str, Any]:
        """Legacy fixed-intent classification method."""

        if not user_question.strip():
            raise ValueError("User question cannot be empty.")

        prompt = QUESTION_CLASSIFICATION_PROMPT.replace(
            "{user_question}", user_question
        )

        response = self.llm.generate(prompt)

        try:
            result = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON returned by the LLM: {response}"
            ) from error

        allowed_intents = {
            "total_revenue",
            "total_orders",
            "unique_customers",
            "total_units_sold",
            "average_order_value",
            "revenue_by_product",
            "top_product_by_revenue",
            "revenue_over_time",
            "dataset_columns",
            "dataset_overview",
            "unknown"
        }

        intent = result.get("intent")

        if intent not in allowed_intents:
            raise ValueError(
                f"Unsupported intent returned by LLM: {intent}"
            )

        confidence = result.get("confidence")

        if (
            isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
        ):
            raise ValueError(
                "LLM returned an invalid confidence score."
            )

        return {
            "intent": intent,
            "confidence": float(confidence)
        }

    def execute_question(
        self,
        intent: str,
        dataset_info: dict[str, Any]
    ) -> dict[str, Any]:
        """Legacy execution method for top-product intent."""

        analysis_result = dataset_info.get("analysis_result", {})
        kpi_results = analysis_result.get("kpi_results", {})
        results = kpi_results.get("results", [])

        if intent == "top_product_by_revenue":

            revenue_kpi = next(
                (
                    item for item in results
                    if item.get("id") == "revenue_by_product"
                ),
                None
            )

            if revenue_kpi is None:
                raise ValueError(
                    "Revenue by product KPI is unavailable."
                )

            products = revenue_kpi.get("value", [])

            if not products:
                raise ValueError(
                    "No product revenue data available."
                )

            top_product = max(
                products,
                key=lambda product: product["revenue"]
            )

            return {
                "intent": intent,
                "result": top_product
            }

        raise ValueError(f"Unsupported intent: {intent}")

    def chat(
        self,
        dataset_id: str,
        conversation_id: str,
        user_question: str
    ) -> dict[str, Any]:

        if not user_question.strip():
            raise ValueError("User question cannot be empty.")

        # 1. Retrieve conversation
        conversation = self.get_conversation(conversation_id)

        # 2. Verify that the conversation belongs to this dataset
        if conversation["dataset_id"] != dataset_id:
            raise ValueError(
                "This conversation does not belong to this dataset."
            )

        # 3. Load dataset and analysis results
        dataset_info = self.load_dataset(dataset_id)
        analysis_result = dataset_info["analysis_result"]

        # 4. Retrieve previous messages
        conversation_history = self.conversation_registry.get_history(
            conversation_id
        )

        # 5. Create analytics tools
        tools = create_analytics_tools(analysis_result)

        tool_map = {
            available_tool.name: available_tool
            for available_tool in tools
        }

        llm_with_tools = self.llm.llm.bind_tools(tools)

        # 6. Prepare conversation messages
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

        messages = [
            SystemMessage(content=system_prompt)
        ]

        # Restore previous conversation history
        for message in conversation_history:

            if message["role"] == "user":
                messages.append(
                    HumanMessage(content=message["content"])
                )

            elif message["role"] == "assistant":
                messages.append(
                    AIMessage(content=message["content"])
                )

        # Add the new question
        messages.append(
            HumanMessage(content=user_question)
        )

        tool_results = []

        # 7. Execute tool-calling loop
        max_tool_rounds = 5

        for _ in range(max_tool_rounds):

            response = llm_with_tools.invoke(messages)

            # If the LLM has finished answering
            if not response.tool_calls:

                answer = response.content

                # Save the new user question
                self.conversation_registry.add_message(
                    conversation_id,
                    "user",
                    user_question
                )

                # Save the assistant's answer
                self.conversation_registry.add_message(
                    conversation_id,
                    "assistant",
                    answer
                )

                return {
                    "dataset_id": dataset_id,
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "tool_results": tool_results
                }

            # Keep the LLM tool-call message
            messages.append(response)

            # Execute selected tools
            for tool_call in response.tool_calls:

                tool_name = tool_call["name"]
                tool_args = tool_call["args"]

                selected_tool = tool_map.get(tool_name)

                if selected_tool is None:
                    result = f"Unknown tool: {tool_name}"

                else:
                    try:
                        result = selected_tool.invoke(tool_args)

                    except Exception as error:
                        result = f"Tool execution error: {str(error)}"

                tool_results.append({
                    "tool": tool_name,
                    "result": result
                })

                # Send tool result back to the LLM
                messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"]
                    )
                )

        raise RuntimeError(
            "Maximum tool execution rounds reached."
        )
    def create_conversation(self, dataset_id: str) -> str:

        # Check that the dataset exists
        dataset_info = self.dataset_registry.get(dataset_id)

        if dataset_info is None:
            raise ValueError("Dataset not found.")

        # Create and save a new conversation
        conversation = self.conversation_registry.create(dataset_id)

        return conversation
    
    def get_conversation(self, conversation_id: str):

        conversation = self.conversation_registry.get(conversation_id)

        if conversation is None:
            raise ValueError("Conversation not found.")

        return conversation

    