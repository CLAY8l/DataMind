
from typing import Any

from app.tools.analytics.kpi_tools import get_kpi


def get_revenue_by_product(
    analysis_result: dict[str, Any]
) -> list[dict[str, Any]]:

    kpi = get_kpi(
        analysis_result,
        "revenue_by_product"
    )

    return kpi["value"]


def get_top_product_by_revenue(
    analysis_result: dict[str, Any]
) -> dict[str, Any]:

    products = get_revenue_by_product(analysis_result)

    if not products:
        raise ValueError("No product revenue data available.")

    return max(
        products,
        key=lambda product: product["revenue"]
    )
