
import csv
from pathlib import Path


def create_gold_dataset(source_path: str, gold_dir: str) -> Path:
    """
    Create the Gold dataset by calculating line_total.
    """

    source_path = Path(source_path)
    gold_dir = Path(gold_dir)

    if not source_path.exists():
        raise FileNotFoundError(f"File not found: {source_path}")

    gold_dir.mkdir(parents=True, exist_ok=True)

    output_path = gold_dir / "sales.csv"

    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = [
            "unit_price",
            "quantity",
            "discount"
        ]

        if reader.fieldnames is None:
            raise ValueError("CSV file has no header")

        for column in required_columns:
            if column not in reader.fieldnames:
                raise ValueError(f"Missing column: {column}")

        fieldnames = reader.fieldnames + ["line_total"]

        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()

            for row in reader:
                unit_price = float(row["unit_price"])
                quantity = int(row["quantity"])
                discount = float(row["discount"])

                line_total = unit_price * quantity * (1 - discount)

                row["line_total"] = round(line_total, 2)

                writer.writerow(row)

    return output_path
