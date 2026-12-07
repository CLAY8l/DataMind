import math
from typing import Any

import numpy as np
import pandas as pd

from app.schemas.analytics import (
    AggregateRequest,
    AggregationMetric,
    KPIDefinition,
    TrendInterval,
    TrendRequest,
)


class AnalyticsInputError(ValueError):
    """Raised when an analytical request does not match the dataset."""


class AnalyticsEngine:
    """Calculate structured descriptive and diagnostic analytics."""

    def overview(self, dataframe: pd.DataFrame) -> dict[str, Any]:
        columns = [
            {
                "name": str(column),
                "dtype": str(dataframe[column].dtype),
                "missing_values": int(dataframe[column].isna().sum()),
            }
            for column in dataframe.columns
        ]
        numeric_statistics: dict[str, dict[str, Any]] = {}
        for column in dataframe.select_dtypes(include=[np.number]).columns:
            values = dataframe[column].dropna()
            numeric_statistics[str(column)] = {
                "count": int(values.count()),
                "sum": self._clean(values.sum()) if not values.empty else None,
                "mean": self._clean(values.mean()) if not values.empty else None,
                "minimum": self._clean(values.min()) if not values.empty else None,
                "maximum": self._clean(values.max()) if not values.empty else None,
                "standard_deviation": (
                    self._clean(values.std()) if len(values) > 1 else None
                ),
            }
        return {
            "row_count": int(len(dataframe)),
            "column_count": int(len(dataframe.columns)),
            "columns": columns,
            "missing_values": {
                str(column): int(dataframe[column].isna().sum())
                for column in dataframe.columns
            },
            "numeric_statistics": numeric_statistics,
        }

    def calculate_kpis(
        self, dataframe: pd.DataFrame, definitions: list[KPIDefinition]
    ) -> list[dict[str, Any]]:
        results = []
        for definition in definitions:
            operation = definition.operation
            result: dict[str, Any] = {
                "name": definition.name,
                "operation": operation,
                "value": None,
            }

            if operation == "percentage":
                numerator = self._numeric_column(
                    dataframe, definition.numerator_column or ""
                ).sum(min_count=1)
                denominator = self._numeric_column(
                    dataframe, definition.denominator_column or ""
                ).sum(min_count=1)
                if pd.isna(numerator) or pd.isna(denominator):
                    result["reason"] = "No numeric values are available."
                elif denominator == 0:
                    result["reason"] = "The denominator is zero."
                else:
                    result["value"] = self._clean(numerator / denominator * 100)

            elif operation == "growth_rate":
                values = self._group_time_periods(
                    dataframe,
                    definition.date_column or "",
                    definition.interval,
                    definition.column or "",
                    "sum",
                )
                values = [
                    (period, value)
                    for period, value in values
                    if value is not None
                ]
                if len(values) < 2:
                    result["reason"] = (
                        "At least two non-empty time periods are required."
                    )
                else:
                    previous = values[-2][1]
                    current = values[-1][1]
                    if previous == 0:
                        result["reason"] = (
                            "Growth rate is undefined when the previous "
                            "period value is zero."
                        )
                    else:
                        result["value"] = self._clean(
                            (current - previous) / previous * 100
                        )
                    result["from_period"] = values[-2][0]
                    result["to_period"] = values[-1][0]

            else:
                if definition.column is not None:
                    self._require_columns(dataframe, [definition.column])
                series = (
                    dataframe[definition.column]
                    if definition.column is not None
                    else None
                )
                if operation == "count":
                    result["value"] = (
                        int(len(dataframe))
                        if series is None
                        else int(series.count())
                    )
                elif operation == "distinct_count":
                    result["value"] = int(series.nunique(dropna=True))
                else:
                    result["value"] = self._clean(
                        self._aggregate(series, operation)
                    )
            results.append(result)
        return results

    def aggregate(
        self, dataframe: pd.DataFrame, request: AggregateRequest
    ) -> dict[str, Any]:
        required_columns = list(request.group_by)
        required_columns.extend(
            metric.column for metric in request.metrics if metric.column
        )
        self._require_columns(dataframe, required_columns)

        working = dataframe[request.group_by].copy()
        for metric in request.metrics:
            if metric.column is None:
                continue
            values = dataframe[metric.column]
            if metric.operation in {"sum", "average"}:
                values = pd.to_numeric(values, errors="coerce")
            working[metric.name] = values

        grouped = working.groupby(
            request.group_by,
            dropna=False,
            sort=False,
            observed=True,
        )
        group_sizes = grouped.size()
        result = pd.DataFrame(index=group_sizes.index)
        for metric in request.metrics:
            if metric.operation == "count" and metric.column is None:
                values = group_sizes
            else:
                metric_groups = grouped[metric.name]
                if metric.operation == "sum":
                    values = metric_groups.agg(
                        lambda group: group.sum(min_count=1)
                    )
                elif metric.operation == "average":
                    values = metric_groups.mean()
                elif metric.operation == "count":
                    values = metric_groups.count()
                elif metric.operation == "minimum":
                    values = metric_groups.min()
                else:
                    values = metric_groups.max()
            result[metric.name] = values

        result = result.reset_index()
        if request.sort_by:
            result = result.sort_values(
                request.sort_by,
                ascending=request.sort_order == "asc",
                na_position="last",
                kind="stable",
            )
        total_groups = len(result)
        result = result.head(request.limit)
        return {
            "group_by": request.group_by,
            "metrics": [
                metric.model_dump(exclude_none=True)
                for metric in request.metrics
            ],
            "total_groups": total_groups,
            "returned_groups": len(result),
            "results": self._records(result),
        }

    def trends(
        self, dataframe: pd.DataFrame, request: TrendRequest
    ) -> dict[str, Any]:
        required_columns = [request.date_column]
        required_columns.extend(
            metric.column for metric in request.metrics if metric.column
        )
        self._require_columns(dataframe, required_columns)
        periods, excluded_rows = self._trend_periods(
            dataframe, request.date_column, request.interval
        )
        results = []
        for period, group in periods:
            row: dict[str, Any] = {"period": period}
            for metric in request.metrics:
                if metric.operation == "count" and metric.column is None:
                    value = len(group)
                elif metric.operation == "count":
                    value = group[metric.column].count()
                else:
                    value = self._aggregate(
                        group[metric.column], metric.operation
                    )
                row[metric.name] = self._clean(value)
            results.append(row)
        return {
            "date_column": request.date_column,
            "interval": request.interval,
            "excluded_rows": excluded_rows,
            "results": results,
        }

    def report(self, dataframe: pd.DataFrame) -> dict[str, Any]:
        numeric_columns = list(
            dataframe.select_dtypes(include=[np.number]).columns
        )
        numeric_kpis = []
        for column in numeric_columns:
            series = self._numeric_column(dataframe, str(column))
            numeric_kpis.extend(
                [
                    {
                        "name": f"{column}_sum",
                        "operation": "sum",
                        "value": self._clean(series.sum(min_count=1)),
                    },
                    {
                        "name": f"{column}_average",
                        "operation": "average",
                        "value": self._clean(series.mean()),
                    },
                ]
            )

        dimensions = []
        for column in dataframe.select_dtypes(
            include=["object", "string", "category", "bool"]
        ).columns:
            top_values = dataframe[column].value_counts(
                dropna=False
            ).head(10)
            dimensions.append(
                {
                    "column": str(column),
                    "top_values": [
                        {
                            "value": self._clean(value),
                            "count": int(count),
                        }
                        for value, count in top_values.items()
                    ],
                }
            )

        trend_summaries = []
        date_columns = self._date_columns(dataframe)
        for date_column in date_columns[:3]:
            metric_columns = numeric_columns[:5]
            metrics = [
                AggregationMetric(
                    name=f"metric_{index + 1}",
                    operation="sum",
                    column=str(column),
                )
                for index, column in enumerate(metric_columns)
            ]
            if not metrics:
                break
            trend_summaries.append(
                {
                    "date_column": str(date_column),
                    "interval": "monthly",
                    "metric_columns": {
                        metric.name: str(column)
                        for metric, column in zip(metrics, metric_columns)
                    },
                    **self.trends(
                        dataframe,
                        TrendRequest(
                            date_column=str(date_column),
                            interval="monthly",
                            metrics=metrics,
                        ),
                    ),
                }
            )

        return {
            **self.overview(dataframe),
            "kpis": numeric_kpis,
            "aggregations": dimensions,
            "trends": trend_summaries,
        }

    def _group_time_periods(
        self,
        dataframe: pd.DataFrame,
        date_column: str,
        interval: TrendInterval,
        value_column: str,
        operation: str,
    ) -> list[tuple[str, Any]]:
        self._require_columns(dataframe, [date_column, value_column])
        periods, _ = self._trend_periods(dataframe, date_column, interval)
        return [
            (
                period,
                self._clean(self._aggregate(group[value_column], operation)),
            )
            for period, group in periods
        ]

    def _trend_periods(
        self,
        dataframe: pd.DataFrame,
        date_column: str,
        interval: TrendInterval,
    ) -> tuple[list[tuple[str, pd.DataFrame]], int]:
        if dataframe.empty:
            return [], 0
        dates = pd.to_datetime(dataframe[date_column], errors="coerce", utc=True)
        invalid_count = int(dates.isna().sum())
        valid = dates.notna()
        if not valid.any():
            raise AnalyticsInputError(
                f"Column '{date_column}' contains no valid dates."
            )

        working = dataframe.loc[valid].copy()
        naive_dates = dates.loc[valid].dt.tz_convert(None)
        if interval == "daily":
            working["_bi_period"] = naive_dates.dt.floor("D")
        else:
            frequency = {
                "weekly": "W-SUN",
                "monthly": "M",
                "yearly": "Y-DEC",
            }[interval]
            working["_bi_period"] = (
                naive_dates.dt.to_period(frequency).dt.start_time
            )

        groups = working.groupby("_bi_period", sort=True, observed=True)
        return [
            (period.strftime("%Y-%m-%d"), group.drop(columns="_bi_period"))
            for period, group in groups
        ], invalid_count

    def _date_columns(self, dataframe: pd.DataFrame) -> list[Any]:
        candidates = []
        for column in dataframe.columns:
            series = dataframe[column]
            if pd.api.types.is_datetime64_any_dtype(series):
                candidates.append(column)
                continue
            if not any(
                marker in str(column).lower()
                for marker in ("date", "time", "timestamp")
            ):
                continue
            non_null = series.dropna()
            if non_null.empty:
                continue
            parsed = pd.to_datetime(non_null, errors="coerce", utc=True)
            if parsed.notna().mean() >= 0.8:
                candidates.append(column)
        return candidates

    def _numeric_column(self, dataframe: pd.DataFrame, column: str) -> pd.Series:
        self._require_columns(dataframe, [column])
        return pd.to_numeric(dataframe[column], errors="coerce")

    @staticmethod
    def _aggregate(series: pd.Series, operation: str) -> Any:
        if operation in {"sum", "average"}:
            values = pd.to_numeric(series, errors="coerce")
            if operation == "sum":
                return values.sum(min_count=1)
            return values.mean()
        if operation == "count":
            return series.count()
        if operation == "minimum":
            return series.min()
        if operation == "maximum":
            return series.max()
        raise AnalyticsInputError(f"Unsupported aggregation: {operation}")

    @staticmethod
    def _require_columns(dataframe: pd.DataFrame, columns: list[str]) -> None:
        missing = sorted(set(columns).difference(dataframe.columns))
        if missing:
            raise AnalyticsInputError(
                f"Unknown dataset column(s): {', '.join(missing)}"
            )

    @classmethod
    def _records(cls, dataframe: pd.DataFrame) -> list[dict[str, Any]]:
        return [
            {
                str(column): cls._clean(value)
                for column, value in row.items()
            }
            for row in dataframe.to_dict(orient="records")
        ]

    @staticmethod
    def _clean(value: Any) -> Any:
        if value is None or value is pd.NA or value is pd.NaT:
            return None
        if isinstance(value, np.generic):
            value = value.item()
        if isinstance(value, (pd.Timestamp,)):
            return value.isoformat()
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if isinstance(value, (str, int, float, bool)):
            return value
        if pd.isna(value):
            return None
        return str(value)
