
import numpy as np
import pandas as pd
from typing import Any


class KPICalculator:

    def calculate(
        self,
        df: pd.DataFrame,
        recommended_kpis: list[dict[str, Any]]
    ) -> dict[str, Any]:

        if df.empty:
            raise ValueError("Cannot calculate KPIs on an empty dataset.")

        results = []

        for kpi in recommended_kpis:
            kpi_id = kpi.get("id")

            calculation = self._calculate_one(df, kpi_id)

            results.append({
                "id": kpi_id,
                "name": kpi["name"],
                "value": calculation["value"],
                "formula_used": calculation["formula"],
                "priority": kpi.get("priority", "medium"),
                "reason": kpi.get("reason", "")
            })

        return {
            "total_calculated": len(results),
            "results": results
        }

    def _calculate_one(
        self,
        df: pd.DataFrame,
        kpi_id: str
    ) -> dict[str, Any]:

        if kpi_id == "total_revenue":
            revenue = self._get_revenue(df)
            return {
                "value": round(float(revenue.sum()), 2),
                "formula": self._revenue_formula(df)
            }

        elif kpi_id == "total_orders":
            self._require_columns(df, ["order_id"])
            return {
                "value": int(df["order_id"].nunique()),
                "formula": "COUNT(DISTINCT order_id)"
            }

        elif kpi_id == "average_order_value":
            self._require_columns(df, ["order_id"])
            total_orders = df["order_id"].nunique()

            if total_orders == 0:
                raise ValueError("Cannot calculate average order value: no orders.")

            revenue = self._get_revenue(df)
            return {
                "value": round(float(revenue.sum() / total_orders), 2),
                "formula": "Total Revenue / Total Orders"
            }

        elif kpi_id == "total_units_sold":
            quantity = self._get_numeric_column(df, "quantity")
            return {
                "value": float(quantity.sum()),
                "formula": "SUM(quantity)"
            }

        elif kpi_id == "unique_customers":
            self._require_columns(df, ["customer_id"])
            return {
                "value": int(df["customer_id"].nunique()),
                "formula": "COUNT(DISTINCT customer_id)"
            }

        elif kpi_id == "revenue_by_product":
            self._require_columns(df, ["product_name"])
            revenue = self._get_revenue(df)

            grouped = (
                pd.DataFrame({
                    "product_name": df["product_name"],
                    "revenue": revenue
                })
                .groupby("product_name", dropna=False)["revenue"]
                .sum()
                .reset_index()
            )

            grouped["revenue"] = grouped["revenue"].round(2)

            return {
                "value": grouped.to_dict(orient="records"),
                "formula": f"GROUP BY product_name; {self._revenue_formula(df)}"
            }

        elif kpi_id == "revenue_over_time":
            self._require_columns(df, ["order_date"])
            revenue = self._get_revenue(df)

            dates = pd.to_datetime(df["order_date"], errors="coerce")

            if dates.isna().any():
                raise ValueError("order_date contains missing or invalid dates.")

            grouped = (
                pd.DataFrame({
                    "order_date": dates.dt.strftime("%Y-%m-%d"),
                    "revenue": revenue
                })
                .groupby("order_date")["revenue"]
                .sum()
                .reset_index()
                .sort_values("order_date")
            )

            grouped["revenue"] = grouped["revenue"].round(2)

            return {
                "value": grouped.to_dict(orient="records"),
                "formula": f"GROUP BY order_date; {self._revenue_formula(df)}"
            }

        else:
            raise ValueError(f"Unsupported KPI: {kpi_id}")

    def _get_revenue(self, df: pd.DataFrame) -> pd.Series:

        required = ["unit_price", "quantity"]
        self._require_columns(df, required)

        unit_price = self._get_numeric_column(df, "unit_price")
        quantity = self._get_numeric_column(df, "quantity")

        revenue = unit_price * quantity

        if "discount" in df.columns:
            discount = self._get_numeric_column(df, "discount")

            if ((discount < 0) | (discount > 1)).any():
                raise ValueError(
                    "discount must be between 0 and 1 "
                    "when represented as a percentage rate."
                )

            revenue = revenue * (1 - discount)

        return revenue

    def _revenue_formula(self, df: pd.DataFrame) -> str:
        if "discount" in df.columns:
            return "SUM(unit_price * quantity * (1 - discount))"

        return "SUM(unit_price * quantity)"

    def _get_numeric_column(
        self,
        df: pd.DataFrame,
        column: str
    ) -> pd.Series:

        self._require_columns(df, [column])

        values = pd.to_numeric(df[column], errors="coerce")

        if values.isna().any() or not np.isfinite(values).all():
            raise ValueError(
                f"Column '{column}' contains missing or invalid numeric values."
            )

        return values

    def _require_columns(
        self,
        df: pd.DataFrame,
        columns: list[str]
    ) -> None:

        missing = [
            column for column in columns
            if column not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Missing required columns: {missing}"
            )
