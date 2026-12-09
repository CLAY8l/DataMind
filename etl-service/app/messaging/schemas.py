from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StorageInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["minio"]
    bucket: str = Field(
        min_length=3,
        max_length=63,
        pattern=r"^[a-z0-9][a-z0-9.-]*[a-z0-9]$",
    )
    object_key: str = Field(min_length=1, max_length=1024)


class PreparedDatasetData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )
    file_name: str = Field(min_length=1, max_length=255)
    file_format: Literal["csv"]
    storage: StorageInfo
    rows: int = Field(ge=0)
    columns: int = Field(ge=1)

    @field_validator("file_name")
    @classmethod
    def validate_file_name(cls, value: str) -> str:
        if value in {".", ".."} or any(char in value for char in ("/", "\\", "\x00")):
            raise ValueError("file_name must be a plain filename")
        return value


class DatasetPreparedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    event_type: Literal["dataset.prepared"]
    event_version: Literal["1.0"]
    occurred_at: datetime
    source: str = Field(min_length=1)
    data: PreparedDatasetData
