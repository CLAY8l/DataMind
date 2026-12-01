
import pandas as pd
from typing import Any


class DatasetProfiler:

    def profile(self, df: pd.DataFrame) -> dict[str, Any]:
        """
        Generate a complete profile of a dataset.
        """

        if df.empty:
            raise ValueError("Cannot profile an empty dataset.")

        profile = {
            "dataset_overview": self._get_overview(df),
            "column_details": self._get_column_details(df),
            "duplicate_rows": int(df.duplicated().sum()),
            "sample_rows": self._get_sample_rows(df)
        }

        return profile

    def _get_overview(self, df: pd.DataFrame) -> dict:
        """
        Extract general dataset information.
        """

        return {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "memory_usage_mb":float(round(
                df.memory_usage(deep=True).sum() / (1024 ** 2), 2
            ))
        }

    def _get_column_details(self, df: pd.DataFrame) -> dict:
        """
        Analyze each column individually.
        """

        details = {}

        for column in df.columns:

            series = df[column]

            missing_count = int(series.isna().sum())

            details[column] = {
                "data_type": str(series.dtype),

                "missing_values": missing_count,

                "missing_percentage": round(
                    (missing_count / len(df)) * 100, 2
                ),

                "unique_values": int(series.nunique()),

                "sample_values": self._get_safe_samples(series),

                "statistics": self._get_statistics(series),

                "potential_role": self._detect_role(
                    column, series
                )
            }

        return details

    def _get_safe_samples(self, series: pd.Series) -> list:
        """
        Return a few sample values, excluding missing values.
        """

        return [
            str(value)
            for value in series.dropna().head(5).tolist()
        ]

    def _get_statistics(self, series: pd.Series) -> dict:
        """
        Calculate descriptive statistics for numeric columns.
        """

        if not pd.api.types.is_numeric_dtype(series):
            return {}

        return {
            "minimum": self._safe_number(series.min()),
            "maximum": self._safe_number(series.max()),
            "mean": self._safe_number(series.mean()),
            "median": self._safe_number(series.median())
        }

    def _safe_number(self, value):
        """
        Convert numeric results into JSON-friendly values.
        """

        if pd.isna(value):
            return None

        return float(value)

    def _detect_role(
        self,
        column: str,
        series: pd.Series
    ) -> str:
        """
        Make a preliminary guess about a column's role.
        """

        name = column.lower()

        # Possible identifiers
        if (
            name.endswith("_id")
            or name == "id"
            or name.endswith("_key")
        ):
            return "identifier"

        # Possible date columns
        if any(word in name for word in ["date", "time", "timestamp"]):
            return "date"

        # Numeric columns
        if pd.api.types.is_numeric_dtype(series):
            return "measure"

        # Other columns
        if series.nunique() <= 20:
            return "category"

        return "descriptive"

    def _get_sample_rows(self, df: pd.DataFrame) -> list:
        """
        Return a small dataset preview.
        """

        return df.head(5).fillna("").astype(str).to_dict(
            orient="records"
        )
