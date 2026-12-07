import pandas as pd
import pytest

from app.analytics.engine import AnalyticsEngine, AnalyticsInputError
from app.schemas.analytics import (
    AggregateRequest,
    AggregationMetric,
    KPIDefinition,
    TrendRequest,
)


@pytest.fixture
def dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "region": ["North", "South", "North", "South"],
            "revenue": [10, 30, 20, 15],
            "quantity": [1, 3, 2, 1],
            "order_date": [
                "2024-01-01",
                "2024-02-01",
                "2024-02-14",
                "2024-03-01",
            ],
        }
    )


def test_calculate_kpis_and_growth(dataframe: pd.DataFrame) -> None:
    engine = AnalyticsEngine()
    results = engine.calculate_kpis(
        dataframe,
        [
            KPIDefinition(name="revenue", operation="sum", column="revenue"),
            KPIDefinition(
                name="revenue_per_unit",
                operation="percentage",
                numerator_column="revenue",
                denominator_column="quantity",
            ),
            KPIDefinition(
                name="monthly_growth",
                operation="growth_rate",
                column="revenue",
                date_column="order_date",
                interval="monthly",
            ),
        ],
    )

    assert results[0]["value"] == 75
    assert results[1]["value"] == pytest.approx(1071.4286)
    assert results[2]["value"] == -70
    assert results[2]["from_period"] == "2024-02-01"
    assert results[2]["to_period"] == "2024-03-01"


def test_growth_skips_periods_without_numeric_values() -> None:
    dataframe = pd.DataFrame(
        {
            "revenue": [None, None],
            "order_date": ["2024-01-01", "2024-02-01"],
        }
    )
    result = AnalyticsEngine().calculate_kpis(
        dataframe,
        [
            KPIDefinition(
                name="growth",
                operation="growth_rate",
                column="revenue",
                date_column="order_date",
            )
        ],
    )

    assert result[0]["value"] is None
    assert "two non-empty time periods" in result[0]["reason"]


def test_aggregate_groups_sorts_and_limits(dataframe: pd.DataFrame) -> None:
    result = AnalyticsEngine().aggregate(
        dataframe,
        AggregateRequest(
            group_by=["region"],
            metrics=[
                AggregationMetric(
                    name="revenue", operation="sum", column="revenue"
                ),
                AggregationMetric(name="orders", operation="count"),
            ],
            sort_by="revenue",
            sort_order="desc",
            limit=1,
        ),
    )

    assert result["total_groups"] == 2
    assert result["returned_groups"] == 1
    assert result["results"] == [
        {"region": "South", "revenue": 45, "orders": 2}
    ]


def test_trends_monthly_aggregation(dataframe: pd.DataFrame) -> None:
    result = AnalyticsEngine().trends(
        dataframe,
        TrendRequest(
            date_column="order_date",
            interval="monthly",
            metrics=[
                AggregationMetric(
                    name="revenue", operation="sum", column="revenue"
                )
            ],
        ),
    )

    assert result["excluded_rows"] == 0
    assert result["results"] == [
        {"period": "2024-01-01", "revenue": 10},
        {"period": "2024-02-01", "revenue": 50},
        {"period": "2024-03-01", "revenue": 15},
    ]


def test_empty_dataset_returns_empty_aggregations() -> None:
    dataframe = pd.DataFrame(columns=["region", "revenue", "order_date"])
    engine = AnalyticsEngine()
    result = engine.aggregate(
        dataframe,
        AggregateRequest(
            group_by=["region"],
            metrics=[
                AggregationMetric(
                    name="revenue", operation="sum", column="revenue"
                )
            ],
        ),
    )

    assert result["total_groups"] == 0
    assert result["results"] == []
    assert engine.trends(
        dataframe,
        TrendRequest(
            date_column="order_date",
            interval="monthly",
            metrics=[
                AggregationMetric(
                    name="revenue", operation="sum", column="revenue"
                )
            ],
        ),
    )["results"] == []
    growth = engine.calculate_kpis(
        dataframe,
        [
            KPIDefinition(
                name="growth",
                operation="growth_rate",
                column="revenue",
                date_column="order_date",
            )
        ],
    )
    assert growth[0]["value"] is None
    assert "two non-empty time periods" in growth[0]["reason"]


def test_aggregate_minimum_maximum_and_missing_group() -> None:
    dataframe = pd.DataFrame(
        {"region": ["North", None], "revenue": [10, 20]}
    )
    result = AnalyticsEngine().aggregate(
        dataframe,
        AggregateRequest(
            group_by=["region"],
            metrics=[
                AggregationMetric(
                    name="lowest", operation="minimum", column="revenue"
                ),
                AggregationMetric(
                    name="highest", operation="maximum", column="revenue"
                ),
            ],
        ),
    )

    assert result["results"] == [
        {"region": "North", "lowest": 10, "highest": 10},
        {"region": None, "lowest": 20, "highest": 20},
    ]


def test_invalid_column_is_reported(dataframe: pd.DataFrame) -> None:
    with pytest.raises(AnalyticsInputError, match="Unknown dataset column"):
        AnalyticsEngine().calculate_kpis(
            dataframe,
            [
                KPIDefinition(
                    name="missing",
                    operation="sum",
                    column="not_a_column",
                )
            ],
        )
