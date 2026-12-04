
import csv
import uuid
from pathlib import Path
from datetime import datetime, timezone


def ingest_csv(source_path: str, bronze_dir: str) -> Path:
    """
    Read a CSV file and store its original data
    with ingestion metadata.
    """

    source_path = Path(source_path)
    bronze_dir = Path(bronze_dir)

    if not source_path.exists():
        raise FileNotFoundError(f"File not found: {source_path}")

    dataset_id = str(uuid.uuid4())
    ingested_at = datetime.now(timezone.utc).isoformat()

    bronze_dir.mkdir(parents=True, exist_ok=True)

    output_path = bronze_dir / f"{dataset_id}.csv"

    with source_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header")

        fieldnames = reader.fieldnames + [
            "source_file",
            "ingested_at",
            "dataset_id"
        ]

        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()

            for row in reader:
                row["source_file"] = source_path.name
                row["ingested_at"] = ingested_at
                row["dataset_id"] = dataset_id

                writer.writerow(row)

    return output_path
