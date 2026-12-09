import csv
import math
import uuid
from pathlib import Path


def create_gold_dataset(source_path: str, gold_dir: str) -> Path:
    """Create a stable-shape BI CSV, adding line_total when inputs support it."""
    source_path = Path(source_path)
    gold_dir = Path(gold_dir)
    if not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")
    gold_dir.mkdir(parents=True, exist_ok=True)
    output_path = gold_dir / f"processed_{uuid.uuid4().hex}.csv"

    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header")
        has_line_total_inputs = all(
            column in reader.fieldnames
            for column in ("unit_price", "quantity", "discount")
        )
        fieldnames = list(reader.fieldnames)
        if has_line_total_inputs and "line_total" not in fieldnames:
            fieldnames.append("line_total")

        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            for row in reader:
                if has_line_total_inputs:
                    values = (
                        row["unit_price"],
                        row["quantity"],
                        row["discount"],
                    )
                    if any(not (value or "").strip() for value in values):
                        row["line_total"] = ""
                    else:
                        total = (
                            float(row["unit_price"])
                            * int(row["quantity"])
                            * (1 - float(row["discount"]))
                        )
                        if not math.isfinite(total):
                            raise ValueError("Non-finite line_total")
                        row["line_total"] = round(total, 2)
                writer.writerow(row)
    return output_path
