
from pathlib import Path
from typing import Any

import pandas as pd


class DatasetExporter:

    def export_selected_columns(
        self,
        dataset: pd.DataFrame,
        selected_columns: list[dict[str, Any]],
        output_path: str
    ) -> str:
        """
        Export only AI-selected columns while preserving
        all original records and values.
        """

        if dataset.empty:
            raise ValueError("Cannot export an empty dataset.")

        # Extract selected column names
        column_names = [
            column["name"]
            for column in selected_columns
            if column.get("relevant") is True
            and column.get("name")
        ]

        if not column_names:
            raise ValueError(
                "No relevant columns were selected for export."
            )

        # Validate selected columns
        missing_columns = [
            name for name in column_names
            if name not in dataset.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Selected columns not found in dataset: {missing_columns}"
            )

        # Keep only selected columns
        prepared_dataset = dataset[column_names].copy()

        # Create output directory
        output_file = Path(output_path)
        output_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Export CSV without DataFrame index
        prepared_dataset.to_csv(
            output_file,
            index=False
        )

        return str(output_file)
