from app.tools.analytics.dataset_tools import (
    get_dataset_columns,
    get_dataset_overview,
)
from app.tools.analytics.kpi_tools import get_kpi
from app.tools.analytics.product_tools import (
    get_revenue_by_product,
    get_top_product_by_revenue,
)
from app.tools.analytics.time_series_tools import (
    get_highest_revenue_day,
    get_revenue_over_time,
)


ANALYSIS_RESULT = {
    "kpi_results": {
        "results": [
            {"id": "total_revenue", "value": 2273.0},
            {
                "id": "revenue_by_product",
                "value": [
                    {"product": "A", "revenue": 100.0},
                    {"product": "B", "revenue": 200.0},
                ],
            },
            {
                "id": "revenue_over_time",
                "value": [
                    {"date": "2025-01-01", "revenue": 30.0},
                    {"date": "2025-01-02", "revenue": 40.0},
                ],
            },
        ]
    },
    "dataset_profile": {
        "dataset_overview": {
            "total_rows": 2,
            "total_columns": 2,
            "memory_usage_mb": 0.1,
        },
        "column_details": {"product": {}, "revenue": {}},
    },
}


def test_analytics_tools_read_dataset_analysis_results():
    assert get_kpi(ANALYSIS_RESULT, "total_revenue")["value"] == 2273.0
    assert get_revenue_by_product(ANALYSIS_RESULT) == [
        {"product": "A", "revenue": 100.0},
        {"product": "B", "revenue": 200.0},
    ]
    assert get_top_product_by_revenue(ANALYSIS_RESULT)["product"] == "B"
    assert get_revenue_over_time(ANALYSIS_RESULT)[1]["revenue"] == 40.0
    assert get_highest_revenue_day(ANALYSIS_RESULT)["date"] == "2025-01-02"
    assert get_dataset_overview(ANALYSIS_RESULT) == {
        "total_rows": 2,
        "total_columns": 2,
        "memory_usage_mb": 0.1,
        "columns": ["product", "revenue"],
    }
    assert get_dataset_columns(ANALYSIS_RESULT) == ["product", "revenue"]
