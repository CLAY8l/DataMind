
from pathlib import Path

from app.bronze import ingest_csv
from app.silver import clean_csv
from app.gold import create_gold_dataset
from app.analytics import calculate_kpis


def test_calculate_kpis(tmp_path):
    source = Path("data/test_datasets/ecommerce.csv")

    # Bronze
    bronze_path = ingest_csv(
        str(source),
        str(tmp_path / "bronze")
    )

    # Silver
    silver_path, _ = clean_csv(
        str(bronze_path),
        str(tmp_path / "silver"),
        str(tmp_path / "quarantine")
    )

    # Gold
    gold_path = create_gold_dataset(
        str(silver_path),
        str(tmp_path / "gold")
    )

    # Analytics
    kpis = calculate_kpis(str(gold_path))

    assert kpis["total_orders"] == 8
    assert kpis["total_revenue"] == 2273.0
    assert kpis["average_order_value"] == 284.12
