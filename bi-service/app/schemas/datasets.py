from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StorageMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["minio"] = "minio"
    bucket: str | None = Field(
        default=None,
        min_length=3,
        max_length=63,
        pattern=r"^[a-z0-9][a-z0-9.-]*[a-z0-9]$",
    )
    object_key: str | None = Field(default=None, min_length=1, max_length=1024)

    @field_validator("object_key")
    @classmethod
    def validate_object_key(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if (
            value.startswith("/")
            or "\\" in value
            or "\x00" in value
            or any(part == ".." for part in value.split("/"))
        ):
            raise ValueError("object_key must be a relative object key")
        return value


class DatasetRegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )
    storage: StorageMetadata = Field(default_factory=StorageMetadata)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetLoadResponse(BaseModel):
    dataset_id: str
    bucket: str
    object_key: str
    rows: int
    columns: int
