
from typing import Any


def get_dataset_overview(
    analysis_result: dict[str, Any]
) -> dict[str, Any]:

    profile = analysis_result.get("dataset_profile", {})

    if not profile:
        raise ValueError("Dataset profile is unavailable.")

    overview = profile.get("dataset_overview", {})
    column_details = profile.get("column_details", {})

    return {
        "total_rows": overview.get("total_rows"),
        "total_columns": overview.get("total_columns"),
        "memory_usage_mb": overview.get("memory_usage_mb"),
        "columns": list(column_details.keys())
    }


def get_dataset_columns(
    analysis_result: dict[str, Any]
) -> list[str]:

    overview = get_dataset_overview(analysis_result)

    return overview["columns"]
