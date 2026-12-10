import asyncio
import csv
import json
import logging
import tempfile
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.analytics import calculate_kpis, profile_csv
from app.bronze import ingest_csv
from app.config import Settings
from app.gold import create_gold_dataset
from app.integrations.bi_client import BIClient, BIRejected, BIUnavailable
from app.messaging.schemas import DatasetPreparedEvent
from app.silver import clean_csv
from app.storage.minio_client import (
    MinioStorage,
    ObjectNotFound,
    PermanentStorageError,
    StorageError,
    StorageUnavailable,
)

logger = logging.getLogger(__name__)


class ProcessingError(Exception):
    pass


class PermanentProcessingError(ProcessingError):
    pass


class TransientProcessingError(ProcessingError):
    pass


def object_keys(dataset_id: str, file_name: str) -> dict[str, str]:
    return {
        "bronze_raw": f"bronze/{dataset_id}/raw/{file_name}",
        "bronze_enriched": f"bronze/{dataset_id}/enriched.csv",
        "bronze_metadata": f"bronze/{dataset_id}/metadata.json",
        "silver": f"silver/{dataset_id}/cleaned.csv",
        "quality": f"silver/{dataset_id}/quality.json",
        "quarantine": f"quarantine/{dataset_id}/rejected.csv",
        "gold": f"gold/{dataset_id}/processed_dataset.csv",
        "manifest": f"etl/{dataset_id}/manifest.json",
    }


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        storage: MinioStorage,
        bi_client: BIClient,
    ):
        self.settings = settings
        self.storage = storage
        self.bi_client = bi_client
        self._dataset_locks: dict[str, tuple[asyncio.Lock, int]] = {}
        self._lock_guard = asyncio.Lock()

    async def process(self, event: DatasetPreparedEvent) -> dict[str, Any]:
        data = event.data
        keys = object_keys(data.dataset_id, data.file_name)
        async with self._dataset_lock(data.dataset_id):
            existing = await asyncio.to_thread(
                self.storage.read_json, keys["manifest"]
            )
            if existing and existing.get("status") == "completed":
                logger.info(
                    "Skipping completed dataset %s (event %s)",
                    data.dataset_id,
                    event.event_id,
                )
                return existing
            return await self._run(event, keys)

    @asynccontextmanager
    async def _dataset_lock(self, dataset_id: str):
        async with self._lock_guard:
            lock, references = self._dataset_locks.get(
                dataset_id, (asyncio.Lock(), 0)
            )
            self._dataset_locks[dataset_id] = (lock, references + 1)
        acquired = False
        try:
            await lock.acquire()
            acquired = True
            yield
        finally:
            if acquired:
                lock.release()
            async with self._lock_guard:
                current = self._dataset_locks.get(dataset_id)
                if current is not None and current[0] is lock:
                    references = current[1] - 1
                    if references == 0:
                        self._dataset_locks.pop(dataset_id, None)
                    else:
                        self._dataset_locks[dataset_id] = (lock, references)

    async def _run(
        self, event: DatasetPreparedEvent, keys: dict[str, str]
    ) -> dict[str, Any]:
        data = event.data
        started_at = datetime.now(timezone.utc).isoformat()
        base_manifest = {
            "dataset_id": data.dataset_id,
            "event_id": str(event.event_id),
            "event_version": event.event_version,
            "occurred_at": event.occurred_at.isoformat(),
            "source": event.source,
            "file_name": data.file_name,
            "file_format": data.file_format,
            "source_bucket": data.storage.bucket,
            "source_object_key": data.storage.object_key,
            "prepared_rows": data.rows,
            "prepared_columns": data.columns,
            "started_at": started_at,
        }
        manifest = {
            **base_manifest,
            "status": "processing",
            "stage": "download",
        }
        await self._write_status(keys["manifest"], manifest)

        try:
            self.settings.temp_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(
                prefix=f"etl-{data.dataset_id}-",
                dir=self.settings.temp_dir,
            ) as workdir:
                root = Path(workdir)
                source_path = root / "prepared.csv"
                await asyncio.to_thread(
                    self.storage.download_file,
                    data.storage.bucket,
                    data.storage.object_key,
                    source_path,
                )

                bronze_dir = root / "bronze"
                bronze_dir.mkdir()
                bronze_path = await asyncio.to_thread(
                    ingest_csv,
                    str(source_path),
                    str(bronze_dir),
                    dataset_id=data.dataset_id,
                    event_id=str(event.event_id),
                    source_filename=data.file_name,
                )
                await asyncio.to_thread(
                    self.storage.upload_file, source_path, keys["bronze_raw"]
                )
                await asyncio.to_thread(
                    self.storage.upload_file, bronze_path, keys["bronze_enriched"]
                )
                await asyncio.to_thread(
                    self.storage.write_json,
                    keys["bronze_metadata"],
                    {
                        **base_manifest,
                        "file_name": data.file_name,
                        "file_format": data.file_format,
                        "prepared_rows": data.rows,
                        "prepared_columns": data.columns,
                        "ingested_at": datetime.now(timezone.utc).isoformat(),
                    },
                )
                checkpoint = {
                    **base_manifest,
                    "status": "processing",
                    "stage": "bronze",
                }
                await self._write_status(keys["manifest"], checkpoint)
                manifest = checkpoint

                silver_dir = root / "silver"
                quarantine_dir = root / "quarantine"
                clean_path, quarantine_path, quality_path = await asyncio.to_thread(
                    clean_csv,
                    str(bronze_path),
                    str(silver_dir),
                    str(quarantine_dir),
                    max_rows=self.settings.max_rows,
                    include_metrics=True,
                )
                quality = json.loads(quality_path.read_text(encoding="utf-8"))
                await asyncio.to_thread(
                    self.storage.upload_file, clean_path, keys["silver"]
                )
                await asyncio.to_thread(
                    self.storage.upload_file, quarantine_path, keys["quarantine"]
                )
                await asyncio.to_thread(
                    self.storage.upload_file,
                    quality_path,
                    keys["quality"],
                    "application/json",
                )
                checkpoint = {
                    **base_manifest,
                    "status": "processing",
                    "stage": "silver",
                    "quality": quality,
                }
                await self._write_status(keys["manifest"], checkpoint)
                manifest = checkpoint

                gold_path = await asyncio.to_thread(
                    create_gold_dataset, str(clean_path), str(root / "gold")
                )
                if gold_path.stat().st_size > self.settings.max_gold_size_mb * 1024 * 1024:
                    raise ValueError(
                        "Gold output exceeds configured BI registration size limit"
                    )
                gold_profile = await asyncio.to_thread(profile_csv, str(gold_path))
                gold_columns = gold_profile["column_names"]
                kpis = None
                if (
                    {"order_id", "line_total"}.issubset(gold_columns)
                    and gold_profile["missing_values"].get("line_total", 0) == 0
                ):
                    kpis = await asyncio.to_thread(calculate_kpis, str(gold_path))
                await asyncio.to_thread(
                    self.storage.upload_file, gold_path, keys["gold"]
                )
                checkpoint = {
                    **base_manifest,
                    "status": "processing",
                    "stage": "gold",
                    "quality": quality,
                    "gold_profile": gold_profile,
                    "kpis": kpis,
                }
                await self._write_status(keys["manifest"], checkpoint)
                manifest = checkpoint

                await self.bi_client.register_dataset(
                    dataset_id=data.dataset_id,
                    bucket=self.storage.bucket,
                    object_key=keys["gold"],
                    metadata={
                        "source": event.source,
                        "event_id": str(event.event_id),
                        "file_format": "csv",
                        "quality": quality,
                        "profile": gold_profile,
                        "kpis": kpis,
                        "gold_object_key": keys["gold"],
                    },
                )
                checkpoint = {
                    **base_manifest,
                    "status": "processing",
                    "stage": "bi_registered",
                    "quality": quality,
                    "gold_profile": gold_profile,
                    "kpis": kpis,
                }
                await self._write_status(keys["manifest"], checkpoint)
                manifest = checkpoint
                result = {
                    **base_manifest,
                    "status": "completed",
                    "stage": "bi_registered",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "outputs": {
                        key: value
                        for key, value in keys.items()
                        if key != "manifest"
                    },
                    "quality": quality,
                    "gold_profile": gold_profile,
                    "kpis": kpis,
                }
                await asyncio.to_thread(
                    self.storage.write_json, keys["manifest"], result
                )
                logger.info(
                    "Completed ETL dataset %s from event %s",
                    data.dataset_id,
                    event.event_id,
                )
                return result
        except ObjectNotFound as error:
            failure: Exception = PermanentProcessingError(
                "Prepared input object does not exist"
            )
            failure.__cause__ = error
        except (PermanentStorageError, BIRejected, ValueError, csv.Error) as error:
            failure = PermanentProcessingError(
                f"Dataset processing rejected ({type(error).__name__})"
            )
            failure.__cause__ = error
        except (StorageUnavailable, BIUnavailable, StorageError, OSError) as error:
            failure = TransientProcessingError(
                f"Dataset processing temporarily unavailable ({type(error).__name__})"
            )
            failure.__cause__ = error
        except Exception as error:
            failure = TransientProcessingError(
                f"Unexpected pipeline failure ({type(error).__name__})"
            )
            failure.__cause__ = error

        logger.error(
            "ETL failed for dataset %s (%s)",
            data.dataset_id,
            type(failure).__name__,
        )
        try:
            await self._write_status(keys["manifest"], {
                **manifest,
                "status": "failed",
                "failed_at": datetime.now(timezone.utc).isoformat(),
                "error": str(failure),
            })
        except StorageError:
            logger.exception("Could not persist ETL failure status")
        raise failure

    async def _write_status(self, object_key: str, value: dict) -> None:
        await asyncio.to_thread(self.storage.write_json, object_key, value)
