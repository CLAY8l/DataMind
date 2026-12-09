import csv
import uuid
from datetime import datetime, timezone
from pathlib import Path


_METADATA_FIELDS = ("source_file", "ingested_at", "dataset_id", "event_id")


def ingest_csv(
    source_path: str,
    bronze_dir: str,
    *,
    dataset_id: str | None = None,
    event_id: str = "",
    source_filename: str | None = None,
) -> Path:
    """Create a metadata-enriched Bronze copy; preserve the raw source separately."""
    source_path = Path(source_path)
    bronze_dir = Path(bronze_dir)
    if not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")

    bronze_dir.mkdir(parents=True, exist_ok=True)
    dataset_id = dataset_id or str(uuid.uuid4())
    ingested_at = datetime.now(timezone.utc).isoformat()
    output_path = bronze_dir / f"{dataset_id}.csv"

    with source_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header")
        metadata_fields = []
        used_fields = set(reader.fieldnames)
        for field in _METADATA_FIELDS:
            candidate = field
            while candidate in used_fields:
                candidate = f"etl_{candidate}"
            metadata_fields.append(candidate)
            used_fields.add(candidate)

        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(
                output, fieldnames=[*reader.fieldnames, *metadata_fields]
            )
            writer.writeheader()
            for row in reader:
                row.update(
                    {
                        metadata_fields[0]: source_filename or source_path.name,
                        metadata_fields[1]: ingested_at,
                        metadata_fields[2]: dataset_id,
                        metadata_fields[3]: event_id,
                    }
                )
                writer.writerow(row)
    return output_path
