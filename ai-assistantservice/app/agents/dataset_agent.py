
from typing import Any

from app.agents.state import DatasetAgentState


class DatasetAgent:

    def __init__(self, graph):
        """
        Initialize the dataset agent.

        Args:
            graph: Compiled LangGraph workflow.
        """
        self.graph = graph

    def analyze_dataset(
        self,
        dataset_id: str,
        file_path: str,
        dataset_description: str = "",
        user_message: str = (
            "Analyze this dataset and recommend relevant KPIs."
        ),
        dataset: Any | None = None,
    ) -> dict[str, Any]:
        """
        Start the dataset analysis workflow.
        """

        initial_state: DatasetAgentState = {
            "dataset_id": dataset_id,
            "file_path": file_path,
            "dataset_description": dataset_description,
            "user_message": user_message,
            "dataset": dataset,
            "selected_columns": [],
            "excluded_columns": [],
            "identified_kpis": [],
            "recommended_kpis": [],
            "conversation_history": [],
            "errors": []
        }

        result = self.graph.invoke(initial_state)

        return result

    def chat(
        self,
        dataset_id: str,
        message: str,
        conversation_history: list[dict[str, str]] | None = None
    ) -> dict[str, Any]:
        """
        Handle a user message about an existing dataset.
        """

        initial_state: DatasetAgentState = {
            "dataset_id": dataset_id,
            "user_message": message,
            "conversation_history": conversation_history or [],
            "errors": []
        }

        result = self.graph.invoke(initial_state)

        return result
