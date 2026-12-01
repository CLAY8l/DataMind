
from typing import TypedDict, Optional, Any


class DatasetAgentState(TypedDict, total=False):

    # Dataset information
    dataset_id: str
    file_path: str
    dataset_profile: dict[str, Any]

    # Dataset understanding
    dataset_description: str
    user_message: str

    # Column analysis
    selected_columns: list[dict[str, Any]]
    excluded_columns: list[dict[str, Any]]

    # KPI analysis
    identified_kpis: list[dict[str, Any]]
    recommended_kpis: list[dict[str, Any]]

    # Conversation
    conversation_history: list[dict[str, str]]

    # Final result and errors
    response: str
    errors: list[str]
