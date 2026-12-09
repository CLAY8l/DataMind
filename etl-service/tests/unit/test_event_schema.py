import json

import pytest
from pydantic import ValidationError

from app.messaging.schemas import DatasetPreparedEvent


def valid_event():
    return {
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
            "rows": 1,
            "columns": 2,
        },
    }


def test_ai_assistant_event_deserializes():
    event = DatasetPreparedEvent.model_validate_json(json.dumps(valid_event()))
    assert event.data.storage.object_key.endswith("prepared_dataset.csv")


def test_event_rejects_non_csv_or_unsafe_dataset_id():
    event = valid_event()
    event["data"]["dataset_id"] = "../unsafe"
    with pytest.raises(ValidationError):
        DatasetPreparedEvent.model_validate(event)
