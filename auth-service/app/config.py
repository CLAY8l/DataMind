from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def _parse_database_url(value: str) -> URL:
    try:
        return make_url(value)
    except ArgumentError:
        raise ValueError("DATABASE_URL must be a valid SQLAlchemy URL.") from None


class Settings(BaseSettings):
    app_name: str = "DataMind Auth Service"
    environment: Literal["development", "test", "production"] = Field(
        default="development",
        validation_alias="APP_ENV",
    )
    postgres_db: str | None = Field(default=None, validation_alias="POSTGRES_DB")
    database_url: SecretStr = Field(min_length=1)
    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = Field(default=15, gt=0, le=60)
    refresh_token_days: int = Field(default=14, gt=0, le=90)
    password_reset_minutes: int = Field(default=30, gt=0, le=120)
    refresh_cookie_secure: bool = True
    refresh_cookie_samesite: str = "lax"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    frontend_base_url: str = "http://localhost:5173"
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, gt=0, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from: str | None = None
    smtp_starttls: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("refresh_cookie_samesite")
    @classmethod
    def validate_cookie_samesite(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"lax", "strict"}:
            raise ValueError("REFRESH_COOKIE_SAMESITE must be lax or strict")
        return normalized

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        database_url = _parse_database_url(
            self.database_url.get_secret_value()
        )
        if database_url.username in {"datamind", "datamind_auth_migrator"}:
            raise ValueError(
                "DATABASE_URL must not use bootstrap or migration credentials."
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

        if not self.postgres_db:
            raise ValueError("POSTGRES_DB is required in production.")

        if database_url.username != "datamind_auth_runtime":
            raise ValueError(
                "Production DATABASE_URL must use datamind_auth_runtime."
            )

        if not self.refresh_cookie_secure:
            raise ValueError(
                "REFRESH_COOKIE_SECURE must be enabled in production."
            )

        database_url_value = self.database_url.get_secret_value()
        secret_values = (
            database_url_value,
            self.jwt_secret.get_secret_value(),
            self.smtp_password.get_secret_value()
            if self.smtp_password is not None
            else "",
        )
        if any("replace_with" in value.lower() for value in secret_values):
            raise ValueError(
                "Production credentials must not contain example placeholders."
            )

        if database_url.query.get("sslmode") not in {
            "require",
            "verify-ca",
            "verify-full",
        }:
            raise ValueError("Production DATABASE_URL must require TLS.")

        if urlsplit(self.frontend_base_url).scheme != "https":
            raise ValueError("FRONTEND_BASE_URL must use HTTPS in production.")

        if any(urlsplit(origin).scheme != "https" for origin in self.cors_origins):
            raise ValueError("Production CORS_ORIGINS must use HTTPS.")

        if self.smtp_host and not self.smtp_starttls:
            raise ValueError("SMTP_STARTTLS must be enabled in production.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
