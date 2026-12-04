
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class StorageInfo(BaseModel):
    provider: Literal["minio"] = "minio"
    bucket: str
    object_key: str


class PreparedDatasetData(BaseModel):
    dataset_id: str
    file_name: str = "prepared_dataset.csv"
    file_format: Literal["csv"] = "csv"
    storage: StorageInfo
    rows: int = Field(ge=0)
    columns: int = Field(ge=1)


class DatasetPreparedEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: Literal["dataset.prepared"] = "dataset.prepared"
    event_version: str = "1.0"
    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    source: str = "ai-assistant-service"
    data: PreparedDatasetData
