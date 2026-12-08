import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def _parse_database_url(value: str) -> URL:
    try:
        return make_url(value)
    except ArgumentError:
        raise ValueError("DATABASE_URL must be a valid SQLAlchemy URL.") from None


class Settings(BaseSettings):
    # Application settings
    app_name: str = "DataMind AI Assistant"
    app_version: str = "1.0.0"
    environment: Literal["development", "test", "production"] = Field(
        default="development",
        validation_alias="APP_ENV",
    )
    debug: bool = False
    cors_origins: str = "http://localhost:5173"
    postgres_db: str | None = Field(default=None, validation_alias="POSTGRES_DB")
    database_url: SecretStr | None = None
    auth_service_base_url: str = "http://localhost:8001"
    auth_service_timeout: float = Field(default=5.0, gt=0)

    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"

    # Dataset settings
    max_upload_size_mb: int = Field(default=50, gt=0)
    data_dir: str = "data"

    # RabbitMQ
    rabbitmq_url: SecretStr
    rabbitmq_connect_timeout_seconds: float = Field(default=5.0, gt=0)
    rabbitmq_publish_timeout_seconds: float = Field(default=15.0, gt=0)
    rabbitmq_close_timeout_seconds: float = Field(default=3.0, gt=0)

    # Silo / MinIO
    s3_endpoint: str = "localhost:9000"
    s3_access_key: SecretStr
    s3_secret_key: SecretStr
    s3_bucket: str = Field(default="datamind-datasets", min_length=3, max_length=63)
    s3_secure: bool = False
    s3_connect_timeout_seconds: float = Field(default=5.0, gt=0)
    s3_read_timeout_seconds: float = Field(default=30.0, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("s3_access_key")
    @classmethod
    def validate_s3_access_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 3:
            raise ValueError("S3_ACCESS_KEY must contain at least 3 characters.")
        return value

    @field_validator("s3_secret_key")
    @classmethod
    def validate_s3_secret_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 8:
            raise ValueError("S3_SECRET_KEY must contain at least 8 characters.")
        return value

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
                "RABBITMQ_URL must include a scheme, host, and credentials."
            )
        return value

    @field_validator("s3_endpoint")
    @classmethod
    def validate_s3_endpoint(cls, value: str) -> str:
        parsed = urlsplit(f"//{value}")
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError(
                "S3_ENDPOINT must be a host and optional valid port."
            ) from error
        if (
            not value.strip()
            or any(character.isspace() for character in value)
            or parsed.netloc.endswith(":")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or (port is not None and not 1 <= port <= 65535)
        ):
            raise ValueError("S3_ENDPOINT must be a host and optional port.")
        return value

    @field_validator("s3_bucket")
    @classmethod
    def validate_s3_bucket(cls, value: str) -> str:
        if (
            re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", value) is None
            or ".." in value
            or ".-" in value
            or "-." in value
        ):
            raise ValueError("S3_BUCKET must be a valid lowercase bucket name.")
        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.database_url is not None:
            database_url = _parse_database_url(
                self.database_url.get_secret_value()
            )
            if database_url.username in {
                "datamind",
                "datamind_auth_runtime",
                "datamind_auth_migrator",
            }:
                raise ValueError(
                    "AI DATABASE_URL must not use a bootstrap or Auth role."
                )
            if (
                self.postgres_db is not None
                and database_url.get_backend_name() != "sqlite"
                and database_url.database != self.postgres_db
            ):
                raise ValueError(
                    "DATABASE_URL database must match POSTGRES_DB exactly."
                )

        if self.environment != "production":
            return self

        if self.database_url is None:
            raise ValueError("DATABASE_URL is required in production.")
        if not self.postgres_db:
            raise ValueError("POSTGRES_DB is required in production.")

        database_url_value = self.database_url.get_secret_value()
        database_url = _parse_database_url(database_url_value)
        if database_url.username != "datamind_ai_runtime":
            raise ValueError(
                "Production DATABASE_URL must use datamind_ai_runtime."
            )
        if database_url.query.get("sslmode") not in {
            "require",
            "verify-ca",
            "verify-full",
        }:
            raise ValueError("Production DATABASE_URL must require TLS.")

        secret_values = (
            database_url_value,
            self.rabbitmq_url.get_secret_value(),
            self.s3_access_key.get_secret_value(),
            self.s3_secret_key.get_secret_value(),
        )
        if any("replace_with" in value.lower() for value in secret_values):
            raise ValueError(
                "Production credentials must not contain example placeholders."
            )

        if not self.s3_secure:
            raise ValueError("S3_SECURE must be enabled in production.")

        if urlsplit(self.auth_service_base_url).scheme != "https":
            raise ValueError("AUTH_SERVICE_BASE_URL must use HTTPS in production.")

        if any(
            urlsplit(origin.strip()).scheme != "https"
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ):
            raise ValueError("Production CORS_ORIGINS must use HTTPS.")

        if urlsplit(self.rabbitmq_url.get_secret_value()).scheme != "amqps":
            raise ValueError("RABBITMQ_URL must use AMQPS in production.")

        return self


settings = Settings()