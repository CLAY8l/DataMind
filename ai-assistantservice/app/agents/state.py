
from typing import TypedDict, Any


class DatasetAgentState(TypedDict, total=False):

    # Dataset information
    dataset_id: str
    file_path: str
    dataset: Any
    dataset_description: str
    

    # Dataset profiling
    dataset_profile: dict[str, Any]

    # Dataset understanding
    dataset_understanding: dict[str, Any]

    # Column analysis
    selected_columns: list[dict[str, Any]]
    excluded_columns: list[dict[str, Any]]

    # KPI analysis
    identified_kpis: list[dict[str, Any]]
    recommended_kpis: list[dict[str, Any]]
    unavailable_kpis: list[dict[str, Any]]
    clarification_questions: list[str]

    # KPI calculation
    kpi_results: dict[str, Any]

    # Conversation
    user_message: str
    conversation_history: list[dict[str, str]]

    # Workflow output
    response: str
    errors: list[str]
