import csv
import hashlib
import json
import math
import re
import uuid
from datetime import date, datetime
from pathlib import Path

_MISSING_VALUES = {"", "na", "n/a", "nan", "null", "none"}


def _normalize_headers(headers: list[str]) -> list[str]:
    normalized = [
        re.sub(r"[^a-z0-9]+", "_", header.strip().lower()).strip("_")
        or f"column_{index}"
        for index, header in enumerate(headers, start=1)
    ]
    if len(set(normalized)) != len(normalized):
        raise ValueError("CSV headers collide after normalization")
    return normalized


def _missing(value: str) -> bool:
    return value.strip().lower() in _MISSING_VALUES


def _parse_date(value: str) -> date:
    return date.fromisoformat(value.strip())


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))


def _infer_type(values: list[str]) -> str:
    present = [value.strip() for value in values if not _missing(value)]
    if not present:
        return "string"
    lowered = {value.lower() for value in present}
    if lowered <= {"true", "false", "yes", "no"}:
        return "boolean"
    if any(re.fullmatch(r"[+-]?0\d+", value) for value in present):
        return "string"
    try:
        for value in present:
            if not re.fullmatch(r"[+-]?\d+", value):
                raise ValueError
            int(value)
        return "integer"
    except ValueError:
        pass
    try:
        if all(math.isfinite(float(value)) for value in present):
            return "number"
    except ValueError:
        pass
    if all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) for value in present):
        return "date"
    try:
        for value in present:
            _parse_datetime(value)
        return "datetime"
    except ValueError:
        return "string"
    return "string"


def _convert(value: str, inferred_type: str):
    value = value.strip()
    if _missing(value):
        return ""
    if inferred_type == "integer":
        return int(value)
    if inferred_type == "number":
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Non-finite number")
        return number
    if inferred_type == "boolean":
        lowered = value.lower()
        if lowered not in {"true", "false", "yes", "no"}:
            raise ValueError("Invalid boolean")
        return "true" if lowered in {"true", "yes"} else "false"
    if inferred_type == "datetime":
        return _parse_datetime(value).isoformat()
    if inferred_type == "date":
        return _parse_date(value).isoformat()
    return value


def clean_csv(
    source_path: str,
    silver_dir: str,
    quarantine_dir: str,
    *,
    max_rows: int = 2_000_000,
    inference_sample_rows: int = 1_000,
    include_metrics: bool = False,
):
    """Normalize and type a general CSV, quarantining malformed and duplicate rows."""
    source_path = Path(source_path)
    silver_dir = Path(silver_dir)
    quarantine_dir = Path(quarantine_dir)
    if not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")
    if max_rows < 1 or inference_sample_rows < 1:
        raise ValueError("Row limits must be positive")

    silver_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex
    clean_path = silver_dir / f"cleaned_{run_id}.csv"
    quarantine_path = quarantine_dir / f"rejected_{run_id}.csv"
    metrics_path = silver_dir / f"quality_{run_id}.json"

    try:
        with source_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source, strict=True)
            original_headers = next(reader, None)
            if not original_headers:
                raise ValueError("CSV file is empty or has no header")
            headers = _normalize_headers(original_headers)
            sample: list[list[str]] = []
            for row in reader:
                if len(row) == len(headers):
                    sample.append(row)
                if len(sample) >= inference_sample_rows:
                    break
    except csv.Error as error:
        raise ValueError(f"Malformed CSV: {error}") from error

    inferred_types = {
        header: _infer_type([row[index] for row in sample])
        for index, header in enumerate(headers)
    }
    required_values = set()
    if {"unit_price", "quantity", "discount"}.issubset(headers):
        inferred_types.update(
            unit_price="number",
            quantity="integer",
            discount="number",
        )
    ecommerce_required = {
        "order_id",
        "customer_id",
        "product_name",
        "unit_price",
        "quantity",
        "discount",
        "order_date",
    }
    if ecommerce_required.issubset(headers):
        required_values.update(ecommerce_required)
    quality = {
        "input_rows": 0,
        "clean_rows": 0,
        "quarantined_rows": 0,
        "exact_duplicates": 0,
        "missing_values": {header: 0 for header in headers},
        "inferred_types": inferred_types,
        "original_headers": original_headers,
        "normalized_headers": headers,
    }
    seen_rows: set[str] = set()
    quarantine_metadata_fields = {}
    used_quarantine_fields = set(headers)
    for field in ("source_row_number", "rejection_reason", "raw_record"):
        candidate = field
        while candidate in used_quarantine_fields:
            candidate = f"etl_{candidate}"
        quarantine_metadata_fields[field] = candidate
        used_quarantine_fields.add(candidate)
    quarantine_fields = [*headers, *quarantine_metadata_fields.values()]

    try:
        with source_path.open("r", encoding="utf-8-sig", newline="") as source, \
             clean_path.open("w", encoding="utf-8", newline="") as clean_file, \
             quarantine_path.open("w", encoding="utf-8", newline="") as quarantine_file:
            reader = csv.reader(source, strict=True)
            next(reader, None)
            clean_writer = csv.DictWriter(clean_file, fieldnames=headers)
            quarantine_writer = csv.DictWriter(
                quarantine_file, fieldnames=quarantine_fields
            )
            clean_writer.writeheader()
            quarantine_writer.writeheader()

            for row_number, raw_row in enumerate(reader, start=2):
                quality["input_rows"] += 1
                if quality["input_rows"] > max_rows:
                    raise ValueError(f"CSV exceeds configured row limit ({max_rows})")
                raw_record = json.dumps(raw_row, ensure_ascii=False)
                record = {
                    header: raw_row[index] if index < len(raw_row) else ""
                    for index, header in enumerate(headers)
                }
                for index, header in enumerate(headers):
                    if index >= len(raw_row) or _missing(raw_row[index]):
                        quality["missing_values"][header] += 1
                reason = None
                if len(raw_row) != len(headers):
                    reason = (
                        f"Malformed record: expected {len(headers)} fields, "
                        f"got {len(raw_row)}"
                    )
                else:
                    missing_required = [
                        column
                        for column in required_values
                        if _missing(record[column])
                    ]
                    if missing_required:
                        reason = f"Missing value: {sorted(missing_required)[0]}"
                    signature = hashlib.sha256(
                        json.dumps(raw_row, ensure_ascii=False).encode("utf-8")
                    ).hexdigest()
                    if reason is None and signature in seen_rows:
                        reason = "Duplicate exact row"
                        quality["exact_duplicates"] += 1
                    else:
                        seen_rows.add(signature)

                converted = {}
                if reason is None:
                    for header, value in record.items():
                        try:
                            converted[header] = _convert(
                                value, inferred_types[header]
                            )
                        except (ValueError, OverflowError) as error:
                            reason = f"Invalid {inferred_types[header]} value in {header}: {error}"
                            break
                    if reason is None and ecommerce_required.issubset(converted) and {
                        "unit_price", "quantity", "discount"
                    }.issubset(converted):
                        if converted["unit_price"] < 0:
                            reason = "Invalid unit_price"
                        elif converted["quantity"] <= 0:
                            reason = "Invalid quantity"
                        elif not 0 <= converted["discount"] <= 1:
                            reason = "Invalid discount"

                if reason:
                    quarantine_writer.writerow({
                        **record,
                        quarantine_metadata_fields["source_row_number"]: row_number,
                        quarantine_metadata_fields["rejection_reason"]: reason,
                        quarantine_metadata_fields["raw_record"]: raw_record,
                    })
                    quality["quarantined_rows"] += 1
                else:
                    clean_writer.writerow(converted)
                    quality["clean_rows"] += 1
    except csv.Error as error:
        raise ValueError(f"Malformed CSV: {error}") from error

    metrics_path.write_text(
        json.dumps(quality, indent=2, sort_keys=True), encoding="utf-8"
    )
    result = (clean_path, quarantine_path, metrics_path)
    return result if include_metrics else result[:2]
