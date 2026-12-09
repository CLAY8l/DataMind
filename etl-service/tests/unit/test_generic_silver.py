import csv

from app.silver import clean_csv


def test_generic_cleaning_infers_types_and_preserves_same_order_id(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(
        " Order ID ,Unit Price,Available,Notes\n"
        "o-1,12.5,true,\n"
        "o-1,8.0,false,n/a\n",
        encoding="utf-8",
    )

    clean, quarantine, metrics_path = clean_csv(
        str(source),
        str(tmp_path / "silver"),
        str(tmp_path / "quarantine"),
        include_metrics=True,
    )

    with clean.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    with quarantine.open(encoding="utf-8", newline="") as file:
        rejected = list(csv.DictReader(file))
    assert len(rows) == 2
    assert not rejected
    assert rows[0] == {
        "order_id": "o-1",
        "unit_price": "12.5",
        "available": "true",
        "notes": "",
    }
    assert '"unit_price": "number"' in metrics_path.read_text(encoding="utf-8")


def test_exact_duplicate_and_malformed_width_are_quarantined(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text("A,B\n1,2\n1,2\n3\n", encoding="utf-8")

    clean, quarantine = clean_csv(
        str(source), str(tmp_path / "silver"), str(tmp_path / "quarantine")
    )

    with clean.open(encoding="utf-8", newline="") as file:
        assert len(list(csv.DictReader(file))) == 1
    with quarantine.open(encoding="utf-8", newline="") as file:
        reasons = [row["rejection_reason"] for row in csv.DictReader(file)]
    assert reasons == [
        "Duplicate exact row",
        "Malformed record: expected 2 fields, got 1",
    ]


def test_quarantine_metadata_does_not_overwrite_user_columns(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(
        "rejection_reason,source_row_number,raw_record\nkeep,1,original\n"
        "bad,2,original,extra\n",
        encoding="utf-8",
    )
    _, quarantine = clean_csv(
        str(source), str(tmp_path / "silver"), str(tmp_path / "quarantine")
    )
    with quarantine.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        row = next(reader)
    assert row["rejection_reason"] == "bad"
    assert row["etl_rejection_reason"] == (
        "Malformed record: expected 3 fields, got 4"
    )
    assert row["raw_record"] == "original"
