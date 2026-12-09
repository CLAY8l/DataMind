
import csv
from pathlib import Path

from app.bronze import ingest_csv
from app.silver import clean_csv


def test_clean_csv(tmp_path):
    # Create Bronze data from the original CSV
    source = Path("data/test_datasets/ecommerce.csv")

    bronze_path = ingest_csv(
        source_path=str(source),
        bronze_dir=str(tmp_path / "bronze")
    )

    # Clean Bronze data
    clean_path, quarantine_path = clean_csv(
        source_path=str(bronze_path),
        silver_dir=str(tmp_path / "silver"),
        quarantine_dir=str(tmp_path / "quarantine")
    )

    # Read cleaned data
    with clean_path.open("r", encoding="utf-8") as file:
        clean_rows = list(csv.DictReader(file))

    # Read rejected data
    with quarantine_path.open("r", encoding="utf-8") as file:
        rejected_rows = list(csv.DictReader(file))

    # Check results
    assert len(clean_rows) == 8
    assert len(rejected_rows) == 0

    assert clean_rows[0]["order_id"] == "1001"
    assert clean_rows[0]["unit_price"] == "750.0"
    assert clean_rows[0]["quantity"] == "1"


def test_clean_csv_rejects_invalid_rows(tmp_path):
    source = tmp_path / "input.csv"

    rows = [
        {
            "order_id": "2001",
            "customer_id": "C001",
            "product_name": "Laptop",
            "unit_price": "750",
            "quantity": "1",
            "discount": "0.10",
            "order_date": "2026-01-10"
        },
        {
            "order_id": "2002",
            "customer_id": "C002",
            "product_name": "Mouse",
            "unit_price": "25",
            "quantity": "0",
            "discount": "0.00",
            "order_date": "2026-01-11"
        },
        {
            "order_id": "2001",
            "customer_id": "C003",
            "product_name": "Keyboard",
            "unit_price": "45",
            "quantity": "1",
            "discount": "0.05",
            "order_date": "2026-01-12"
        }
    ]

    with source.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    bronze_path = ingest_csv(
        source_path=str(source),
        bronze_dir=str(tmp_path / "bronze")
    )

    clean_path, quarantine_path = clean_csv(
        source_path=str(bronze_path),
        silver_dir=str(tmp_path / "silver"),
        quarantine_dir=str(tmp_path / "quarantine")
    )

    with clean_path.open("r", encoding="utf-8") as file:
        clean_rows = list(csv.DictReader(file))

    with quarantine_path.open("r", encoding="utf-8") as file:
        rejected_rows = list(csv.DictReader(file))

    assert len(clean_rows) == 2
    assert len(rejected_rows) == 1

    reasons = [row["rejection_reason"] for row in rejected_rows]

    assert "Invalid quantity" in reasons
    assert clean_rows[0]["order_id"] == clean_rows[1]["order_id"]
