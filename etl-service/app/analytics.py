
import csv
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
