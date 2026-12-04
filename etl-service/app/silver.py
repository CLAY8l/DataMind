
import csv
from pathlib import Path
from datetime import datetime


def clean_csv(source_path: str, silver_dir: str, quarantine_dir: str):
    """
    Clean Bronze CSV data and separate invalid rows.
    """

    source_path = Path(source_path)
    silver_dir = Path(silver_dir)
    quarantine_dir = Path(quarantine_dir)

    if not source_path.exists():
        raise FileNotFoundError(f"File not found: {source_path}")

    silver_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    clean_path = silver_dir / "cleaned_data.csv"
    quarantine_path = quarantine_dir / "rejected_data.csv"

    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = [
            "order_id",
            "customer_id",
            "product_name",
            "unit_price",
            "quantity",
            "discount",
            "order_date"
        ]

        if reader.fieldnames is None:
            raise ValueError("CSV file has no header")

        missing_columns = [
            column for column in required_columns
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(f"Missing columns: {missing_columns}")

        fieldnames = reader.fieldnames

        clean_rows = []
        rejected_rows = []
        seen_order_ids = set()

        for row in reader:
            try:
                # Check missing values
                for column in required_columns:
                    if not row[column] or not row[column].strip():
                        raise ValueError(f"Missing value: {column}")

                # Convert data types
                order_id = row["order_id"].strip()
                customer_id = row["customer_id"].strip()
                product_name = row["product_name"].strip()

                unit_price = float(row["unit_price"])
                quantity = int(row["quantity"])
                discount = float(row["discount"])

                order_date = datetime.strptime(
                    row["order_date"].strip(), "%Y-%m-%d"
                ).date()

                # Validate values
                if unit_price < 0:
                    raise ValueError("Invalid unit_price")

                if quantity <= 0:
                    raise ValueError("Invalid quantity")

                if not 0 <= discount <= 1:
                    raise ValueError("Invalid discount")

                if order_id in seen_order_ids:
                    raise ValueError("Duplicate order_id")

                seen_order_ids.add(order_id)

                # Store cleaned values
                clean_rows.append({
                    **row,
                    "order_id": order_id,
                    "customer_id": customer_id,
                    "product_name": product_name,
                    "unit_price": unit_price,
                    "quantity": quantity,
                    "discount": discount,
                    "order_date": order_date.isoformat()
                })

            except (ValueError, TypeError) as error:
                rejected_rows.append({
                    **row,
                    "rejection_reason": str(error)
                })

    # Write clean data
    with clean_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(clean_rows)

    # Write rejected data
    with quarantine_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames + ["rejection_reason"]
        )
        writer.writeheader()
        writer.writerows(rejected_rows)

    return clean_path, quarantine_path
