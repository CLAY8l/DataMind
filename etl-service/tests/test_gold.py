
from pathlib import Path
import csv

from app.bronze import ingest_csv
from app.silver import clean_csv
from app.gold import create_gold_dataset


def test_create_gold_dataset(tmp_path):
    source = Path("data/test_datasets/ecommerce.csv")

    # Bronze
    bronze_path = ingest_csv(
        source_path=str(source),
        bronze_dir=str(tmp_path / "bronze")
    )

    # Silver
    silver_path, _ = clean_csv(
        source_path=str(bronze_path),
        silver_dir=str(tmp_path / "silver"),
        quarantine_dir=str(tmp_path / "quarantine")
    )

    # Gold
    gold_path = create_gold_dataset(
        source_path=str(silver_path),
        gold_dir=str(tmp_path / "gold")
    )

    assert gold_path.exists()

    with gold_path.open("r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    assert len(rows) == 8

    assert "line_total" in rows[0]

    # First order: 750 * 1 * (1 - 0.10) = 675
    assert float(rows[0]["line_total"]) == 675.0
