import asyncio
import shutil
from pathlib import Path

from app.integrations.bi_client import BIUnavailable
from app.messaging.schemas import DatasetPreparedEvent
from app.pipeline import Pipeline, TransientProcessingError, object_keys
from app.storage.minio_client import StorageUnavailable


class FakeStorage:
    bucket = "datamind-datasets"

    def __init__(self, source, fail_key=None):
        self.source = source
        self.fail_key = fail_key
        self.objects = {}
        self.manifest = {}
        self.uploaded = []

    def read_json(self, key):
        return self.manifest.get(key)

    def write_json(self, key, value):
        self.manifest[key] = value
        return key

    def download_file(self, bucket, key, destination):
        shutil.copyfile(self.source, destination)
        return destination

    def upload_file(self, path, key, content_type="text/csv"):
        if key == self.fail_key:
            raise StorageUnavailable("temporary storage failure")
        self.objects[key] = Path(path).read_bytes()
        self.uploaded.append(key)
        return key


class FakeBI:
    def __init__(self):
        self.registrations = []

    async def register_dataset(self, **kwargs):
        self.registrations.append(kwargs)
        return {"dataset_id": kwargs["dataset_id"]}


class FailingBI:
    async def register_dataset(self, **kwargs):
        raise BIUnavailable("BI service unavailable")


def make_event():
    return DatasetPreparedEvent.model_validate({
        "event_id": "d40745f6-f8be-4d78-9690-c7e67cc985a3",
        "event_type": "dataset.prepared",
        "event_version": "1.0",
        "occurred_at": "2026-12-09T12:00:00Z",
        "source": "ai-assistant-service",
        "data": {
            "dataset_id": "dataset-1",
            "file_name": "prepared_dataset.csv",
            "file_format": "csv",
            "storage": {
                "provider": "minio",
                "bucket": "datamind-datasets",
                "object_key": "prepared/dataset-1/prepared_dataset.csv",
            },
            "rows": 2,
            "columns": 7,
        },
    })


def test_pipeline_runs_all_stages_then_registers_bi(tmp_path, etl_settings):
    source = tmp_path / "prepared.csv"
    source.write_text(
        "order_id,unit_price,quantity,discount\n"
        "order-1,10,2,0.1\n"
        "order-1,5,1,0\n",
        encoding="utf-8",
    )
    storage = FakeStorage(source)
    bi = FakeBI()
    result = asyncio.run(Pipeline(etl_settings, storage, bi).process(make_event()))

    keys = object_keys("dataset-1", "prepared_dataset.csv")
    assert result["status"] == "completed"
    assert result["quality"]["clean_rows"] == 2
    assert result["kpis"]["total_orders"] == 1
    assert keys["bronze_raw"] in storage.uploaded
    assert keys["silver"] in storage.uploaded
    assert keys["quarantine"] in storage.uploaded
    assert keys["gold"] in storage.uploaded
    assert storage.manifest[keys["manifest"]]["status"] == "completed"
    assert storage.manifest[keys["manifest"]]["prepared_rows"] == 2
    assert storage.manifest[keys["manifest"]]["prepared_columns"] == 7
    assert bi.registrations[0]["bucket"] == "datamind-datasets"
    assert bi.registrations[0]["object_key"] == keys["gold"]


def test_pipeline_repeat_event_is_idempotent(tmp_path, etl_settings):
    source = tmp_path / "prepared.csv"
    source.write_text("name,score\nAlice,4\n", encoding="utf-8")
    storage = FakeStorage(source)
    bi = FakeBI()
    pipeline = Pipeline(etl_settings, storage, bi)
    event = make_event()
    first = asyncio.run(pipeline.process(event))
    upload_count = len(storage.uploaded)
    second = asyncio.run(pipeline.process(event))
    assert first["status"] == second["status"] == "completed"
    assert len(storage.uploaded) == upload_count
    assert len(bi.registrations) == 1


def test_pipeline_stops_before_gold_and_bi_when_silver_upload_fails(
    tmp_path, etl_settings
):
    source = tmp_path / "prepared.csv"
    source.write_text("name,score\nAlice,4\n", encoding="utf-8")
    keys = object_keys("dataset-1", "prepared_dataset.csv")
    storage = FakeStorage(source, fail_key=keys["silver"])
    bi = FakeBI()
    pipeline = Pipeline(etl_settings, storage, bi)
    try:
        asyncio.run(pipeline.process(make_event()))
    except TransientProcessingError:
        pass
    else:
        raise AssertionError("Silver upload failure should fail the pipeline")
    assert keys["gold"] not in storage.uploaded
    assert not bi.registrations


def test_pipeline_failure_preserves_last_checkpoint_and_quality(
    tmp_path, etl_settings
):
    source = tmp_path / "prepared.csv"
    source.write_text(
        "order_id,unit_price,quantity,discount\n"
        "order-1,10,2,0.1\n"
        "order-2,5,1,0\n",
        encoding="utf-8",
    )
    storage = FakeStorage(source)
    pipeline = Pipeline(etl_settings, storage, FailingBI())

    try:
        asyncio.run(pipeline.process(make_event()))
    except TransientProcessingError:
        pass
    else:
        raise AssertionError("BI registration failure should fail the pipeline")

    manifest_key = object_keys("dataset-1", "prepared_dataset.csv")["manifest"]
    manifest = storage.manifest[manifest_key]
    assert manifest["status"] == "failed"
    assert manifest["stage"] == "gold"
    assert manifest["quality"]["input_rows"] == 2
    assert manifest["gold_profile"]["rows"] == 2
    assert manifest["failed_at"]


def test_object_keys_are_dataset_specific():
    first = object_keys("dataset-a", "prepared.csv")
    second = object_keys("dataset-b", "prepared.csv")
    assert first["gold"] != second["gold"]
