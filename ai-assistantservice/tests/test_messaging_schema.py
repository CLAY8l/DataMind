
import json

from app.messaging.schemas import (
    DatasetPreparedEvent,
    PreparedDatasetData,
    StorageInfo,
)


def test_dataset_prepared_event():

    event = DatasetPreparedEvent(
        data=PreparedDatasetData(
            dataset_id="dataset-123",
            file_name="prepared_dataset.csv",
            storage=StorageInfo(
                bucket="datamind-datasets",
                object_key="prepared/dataset-123/prepared_dataset.csv",
            ),
            rows=30,
            columns=10,
        )
    )

    # Convert event to JSON
    event_json = event.model_dump_json()

    # Verify JSON structure
    payload = json.loads(event_json)

    assert payload["event_type"] == "dataset.prepared"
    assert payload["event_version"] == "1.0"
    assert payload["source"] == "ai-assistant-service"

    assert payload["data"]["dataset_id"] == "dataset-123"
    assert payload["data"]["storage"]["provider"] == "minio"
    assert payload["data"]["rows"] == 30
    assert payload["data"]["columns"] == 10

    assert payload["event_id"] is not None
    assert payload["occurred_at"] is not None
