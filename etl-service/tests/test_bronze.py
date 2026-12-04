
from pathlib import Path
import csv

from app.bronze import ingest_csv


def test_ingest_csv(tmp_path):
    source = Path("data/test_datasets/ecommerce.csv")

    output = ingest_csv(
        source_path=str(source),
        bronze_dir=str(tmp_path / "bronze")
    )

    assert output.exists()

    with output.open("r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    assert len(rows) == 8

    assert "source_file" in rows[0]
    assert "ingested_at" in rows[0]
    assert "dataset_id" in rows[0]

    assert rows[0]["order_id"] == "1001"
    assert rows[0]["product_name"] == "Laptop"
