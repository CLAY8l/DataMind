
import csv
from collections import Counter
from pathlib import Path


def calculate_kpis(source_path: str) -> dict:
    """
    Calculate business KPIs from the Gold sales dataset.
    """

    source_path = Path(source_path)

    if not source_path.exists():
        raise FileNotFoundError(f"File not found: {source_path}")

    total_revenue = 0.0
    total_orders = 0
    seen_orders = set()

    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV file has no header")

        if "order_id" not in reader.fieldnames:
            raise ValueError("Missing column: order_id")

        if "line_total" not in reader.fieldnames:
            raise ValueError("Missing column: line_total")

        for row in reader:
            order_id = row["order_id"]
            line_total = float(row["line_total"])

            total_revenue += line_total
            seen_orders.add(order_id)

    total_orders = len(seen_orders)

    average_order_value = (
        total_revenue / total_orders if total_orders > 0 else 0
    )

    return {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "average_order_value": round(average_order_value, 2)
    }


def profile_csv(source_path: str) -> dict:
    """Return bounded-memory row, column, and null statistics for a CSV."""
    source_path = Path(source_path)
    if not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")

    row_count = 0
    missing = Counter()
    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header")
        columns = reader.fieldnames
        for row in reader:
            row_count += 1
            for column in columns:
                if not (row.get(column) or "").strip():
                    missing[column] += 1
    return {
        "rows": row_count,
        "columns": len(columns),
        "column_names": columns,
        "missing_values": {column: missing[column] for column in columns},
    }
