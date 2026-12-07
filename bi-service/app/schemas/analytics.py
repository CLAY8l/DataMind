from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Operation = Literal[
    "sum",
    "average",
    "count",
    "minimum",
    "maximum",
    "distinct_count",
]
TrendInterval = Literal["daily", "weekly", "monthly", "yearly"]


class KPIDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    operation: Literal[
        "sum",
        "average",
        "count",
        "minimum",
        "maximum",
        "distinct_count",
        "percentage",
        "growth_rate",
    ]
    column: str | None = Field(default=None, min_length=1)
    numerator_column: str | None = Field(default=None, min_length=1)
    denominator_column: str | None = Field(default=None, min_length=1)
    date_column: str | None = Field(default=None, min_length=1)
    interval: TrendInterval = "monthly"

    @model_validator(mode="after")
    def validate_operation_fields(self) -> "KPIDefinition":
        if self.operation in {
            "sum",
            "average",
            "minimum",
            "maximum",
            "distinct_count",
        } and self.column is None:
            raise ValueError(f"{self.operation} requires a column")
        if self.operation == "percentage" and (
            self.numerator_column is None or self.denominator_column is None
        ):
            raise ValueError(
                "percentage requires numerator_column and denominator_column"
            )
        if self.operation == "growth_rate" and (
            self.column is None or self.date_column is None
        ):
            raise ValueError("growth_rate requires column and date_column")
        return self


class KPIRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    definitions: list[KPIDefinition] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_unique_names(self) -> "KPIRequest":
        names = [definition.name for definition in self.definitions]
        if len(names) != len(set(names)):
            raise ValueError("KPI names must be unique")
        return self


class AggregationMetric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    operation: Literal["sum", "average", "count", "minimum", "maximum"]
    column: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_column(self) -> "AggregationMetric":
        if self.operation != "count" and self.column is None:
            raise ValueError(f"{self.operation} requires a column")
        return self


class AggregateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group_by: list[str] = Field(min_length=1, max_length=10)
    metrics: list[AggregationMetric] = Field(min_length=1, max_length=20)
    sort_by: str | None = None
    sort_order: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def validate_names(self) -> "AggregateRequest":
        if len(self.group_by) != len(set(self.group_by)):
            raise ValueError("group_by columns must be unique")
        names = [metric.name for metric in self.metrics]
        if len(names) != len(set(names)):
            raise ValueError("metric names must be unique")
        if set(names).intersection(self.group_by):
            raise ValueError("metric names cannot match group_by columns")
        if self.sort_by and self.sort_by not in set(self.group_by + names):
            raise ValueError("sort_by must be a group_by column or metric name")
        return self


class TrendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_column: str = Field(min_length=1)
    interval: TrendInterval = "monthly"
    metrics: list[AggregationMetric] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_metric_names(self) -> "TrendRequest":
        names = [metric.name for metric in self.metrics]
        if len(names) != len(set(names)):
            raise ValueError("metric names must be unique")
        return self
