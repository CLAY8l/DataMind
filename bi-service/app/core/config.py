from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DataMind BI Service"
    app_version: str = "1.0.0"
    log_level: str = "INFO"
    data_dir: Path = Path("data")
    cors_origins: str = "http://localhost:5173"

    s3_endpoint: str = "localhost:9000"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_secure: bool = False
    s3_bucket: str = Field(
        default="datamind-datasets",
        min_length=3,
        max_length=63,
        pattern=r"^[a-z0-9][a-z0-9.-]*[a-z0-9]$",
    )
    processed_object_key_template: str = (
        "processed/{dataset_id}/processed_dataset.csv"
    )
    max_dataset_size_mb: int = Field(default=100, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("processed_object_key_template")
    @classmethod
    def validate_object_key_template(cls, value: str) -> str:
        try:
            object_key = value.format(dataset_id="dataset-id")
        except (KeyError, ValueError) as error:
            raise ValueError(
                "Object key template must use valid format placeholders."
            ) from error
        if not value or "{dataset_id}" not in value or object_key.startswith("/"):
            raise ValueError(
                "Object key template must be relative and include {dataset_id}."
            )
        return value

    @property
    def dataset_registry_path(self) -> Path:
        return self.data_dir / "dataset_registry.json"

    @property
    def allowed_cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
