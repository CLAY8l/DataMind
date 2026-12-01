from typing import Any


def get_kpi(
    analysis_result: dict[str, Any],
    kpi_id: str
) -> dict[str, Any]:

    kpi_results = analysis_result.get(
        "kpi_results", {}
    )

    results = kpi_results.get("results", [])

    for kpi in results:
        if kpi.get("id") == kpi_id:
            return kpi

    raise ValueError(
        f"KPI not found: {kpi_id}"
    )