
from typing import Any

from app.tools.analytics.kpi_tools import get_kpi


def get_revenue_over_time(
    analysis_result: dict[str, Any]
) -> list[dict[str, Any]]:

    kpi = get_kpi(
        analysis_result,
        "revenue_over_time"
    )

    return kpi["value"]


def get_highest_revenue_day(
    analysis_result: dict[str, Any]
) -> dict[str, Any]:

    daily_revenue = get_revenue_over_time(analysis_result)

    if not daily_revenue:
        raise ValueError("No daily revenue data available.")

    return max(
        daily_revenue,
        key=lambda day: day["revenue"]
    )
