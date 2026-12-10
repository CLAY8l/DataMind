import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_cors_origins(value: str) -> list[str]:
    origins = [
        origin.strip().rstrip("/")
        for origin in value.split(",")
        if origin.strip()
    ]
    if not origins or "*" in origins:
        raise ValueError("ETL_CORS_ORIGINS must contain explicit origins")
    for origin in origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError("ETL_CORS_ORIGINS must contain HTTP(S) origins")
    return origins


class Settings(BaseSettings):
    rabbitmq_url: SecretStr
    rabbitmq_exchange: str = "datamind.events"
    rabbitmq_queue: str = "datamind.etl.dataset-prepared"
    rabbitmq_routing_key: str = "dataset.prepared"
    rabbitmq_retry_queue: str = "datamind.etl.dataset-prepared.retry"
    rabbitmq_dead_letter_exchange: str = "datamind.etl.dead"
    rabbitmq_dead_letter_queue: str = "datamind.etl.dataset-prepared.dlq"
    rabbitmq_max_retries: int = Field(default=3, ge=0, le=10)
    rabbitmq_retry_delay_ms: int = Field(default=30_000, ge=100, le=3_600_000)
    rabbitmq_prefetch: int = Field(default=1, ge=1, le=100)
    rabbitmq_connect_timeout_seconds: float = Field(default=5, gt=0)

    minio_endpoint: str = "minio:9000"
    minio_access_key: SecretStr
    minio_secret_key: SecretStr
    minio_bucket: str = "datamind-datasets"
    minio_secure: bool = False
    minio_connect_timeout_seconds: float = Field(default=5, gt=0)
    minio_read_timeout_seconds: float = Field(default=60, gt=0)

    bi_service_base_url: str = "http://bi-service:8002"
    bi_timeout_seconds: float = Field(default=10, gt=0)
    bi_max_retries: int = Field(default=3, ge=1, le=10)
    ai_service_base_url: str = "http://localhost:8000"
    ai_service_timeout_seconds: float = Field(default=5, gt=0)
    cors_origins: str = "http://localhost:5173"
    temp_dir: Path = Path("/tmp/datamind-etl")
    max_dataset_size_mb: int = Field(default=200, gt=0)
    max_gold_size_mb: int = Field(default=90, gt=0)
    max_rows: int = Field(default=2_000_000, gt=0)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    model_config = SettingsConfigDict(
        env_prefix="ETL_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("rabbitmq_url")
    @classmethod
    def validate_rabbitmq_url(cls, value: SecretStr) -> SecretStr:
        parsed = urlsplit(value.get_secret_value())
        if (
            parsed.scheme not in {"amqp", "amqps"}
            or not parsed.hostname
            or not parsed.username
            or not parsed.password
        ):
            raise ValueError(
                "ETL_RABBITMQ_URL must include a scheme, host, and credentials"
            )
        return value

    @field_validator("minio_access_key")
    @classmethod
    def validate_access_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 3:
            raise ValueError("ETL_MINIO_ACCESS_KEY is too short")
        return value

    @field_validator("minio_secret_key")
    @classmethod
    def validate_secret_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 8:
            raise ValueError("ETL_MINIO_SECRET_KEY is too short")
        return value

    @field_validator("minio_endpoint")
    @classmethod
    def validate_minio_endpoint(cls, value: str) -> str:
        parsed = urlsplit(f"//{value}")
        if (
            not value.strip()
            or any(character.isspace() for character in value)
            or not parsed.hostname
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("ETL_MINIO_ENDPOINT must be a host and optional port")
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("ETL_MINIO_ENDPOINT has an invalid port") from error
        if port is not None and not 1 <= port <= 65535:
            raise ValueError("ETL_MINIO_ENDPOINT port is out of range")
        return value

    @field_validator("bi_service_base_url")
    @classmethod
    def validate_bi_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("ETL_BI_SERVICE_BASE_URL must be an HTTP(S) URL")
        return value.rstrip("/")

    @field_validator("ai_service_base_url")
    @classmethod
    def validate_ai_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("ETL_AI_SERVICE_BASE_URL must be an HTTP(S) URL")
        return value.rstrip("/")

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        origins = parse_cors_origins(value)
        return ",".join(origins)

    @property
    def allowed_cors_origins(self) -> list[str]:
        return parse_cors_origins(self.cors_origins)

    @field_validator("minio_bucket")
    @classmethod
    def validate_bucket(cls, value: str) -> str:
        if re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", value) is None:
            raise ValueError("ETL_MINIO_BUCKET must be a valid lowercase bucket")
        return value
