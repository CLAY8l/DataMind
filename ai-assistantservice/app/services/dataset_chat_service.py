
from typing import Any

from app.llm.ollama_client import OllamaClient
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_registry import DatasetRegistry

import json
from app.prompts.chat_prompts import QUESTION_CLASSIFICATION_PROMPT



class DatasetChatService:

    def __init__(self):
        self.llm = OllamaClient()
        self.dataset_loader = DatasetLoader()
        self.dataset_registry = DatasetRegistry()
    
    def load_dataset(self, dataset_id: str) -> dict[str, Any]:
        """
        Retrieve an existing dataset and load it into a DataFrame.
        """

        # 1. Retrieve dataset information from the registry
        dataset_info = self.dataset_registry.get(dataset_id)

        if dataset_info is None:
            raise ValueError(
                f"Dataset not found: {dataset_id}"
            )

        # 2. Retrieve the original file path
        file_path = dataset_info.get("file_path")

        if not file_path:
            raise ValueError(
                f"No file path found for dataset: {dataset_id}"
            )

        # 3. Load the dataset
        df = self.dataset_loader.load(file_path)

        # 4. Return dataset information and DataFrame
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
        """
        Understand the user's question and identify its intent.
        """

        if not user_question.strip():
            raise ValueError("User question cannot be empty.")

        # 1. Build the classification prompt
        prompt = QUESTION_CLASSIFICATION_PROMPT.replace(
            "{user_question}",
            user_question
        )

        # 2. Ask the LLM to classify the question
        response = self.llm.generate(prompt)

        # 3. Parse the JSON response
        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON returned by the LLM: {response}"
            ) from error

        # 4. Validate the intent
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

        # 5. Validate confidence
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

        analysis_result = dataset_info.get("analysis_result", {})
        kpi_results = analysis_result.get("kpi_results", {})
        results = kpi_results.get("results", [])

        # Find the requested KPI
        if intent == "top_product_by_revenue":

            revenue_kpi = next(
                (
                    item for item in results
                    if item.get("id") == "revenue_by_product"
                ),
                None
            )

            if revenue_kpi is None:
                raise ValueError("Revenue by product KPI is unavailable.")

            products = revenue_kpi.get("value", [])

            if not products:
                raise ValueError("No product revenue data available.")

            top_product = max(
                products,
                key=lambda product: product["revenue"]
            )

            return {
                "intent": intent,
                "result": top_product
            }

        raise ValueError(f"Unsupported intent: {intent}")
        