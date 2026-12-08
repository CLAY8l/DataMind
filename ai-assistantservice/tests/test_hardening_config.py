import pytest
from pydantic import SecretStr, ValidationError

from app.config import Settings


def create_settings(**overrides):
    values = {
        "rabbitmq_url": "amqp://publisher:long-password@localhost/%2F",
        "s3_access_key": "application-key",
        "s3_secret_key": "application-secret",
        "_env_file": None,
    }
    values.update(overrides)
    return Settings(**values)


def test_secret_settings_are_wrapped_and_not_represented():
    settings = create_settings(
        database_url="postgresql+psycopg://user:secret@localhost/data"
    )

    assert isinstance(settings.database_url, SecretStr)
    assert "application-secret" not in repr(settings)
    assert "long-password" not in repr(settings)
    assert "user:secret@" not in repr(settings)


@pytest.mark.parametrize(
    "endpoint",
    [
        "",
        "http://localhost:9000",
        "localhost:99999",
        "user@localhost:9000",
        "localhost:",
        "host name:9000",
    ],
)
def test_invalid_s3_endpoint_is_rejected(endpoint):
    with pytest.raises(ValidationError):
        create_settings(s3_endpoint=endpoint)


def test_production_requires_database_tls_and_secure_service_urls():
    common = {
        "APP_ENV": "production",
        "POSTGRES_DB": "DataMind",
        "database_url": (
            "postgresql+psycopg://datamind_ai_runtime:password@localhost/"
            "DataMind?sslmode=require"
        ),
        "auth_service_base_url": "https://auth.example.test",
        "cors_origins": "https://app.example.test",
        "rabbitmq_url": "amqps://publisher:long-password@rabbitmq/%2F",
        "s3_secure": True,
    }

    settings = create_settings(**common)
    assert settings.environment == "production"

    with pytest.raises(ValidationError, match="DATABASE_URL"):
        create_settings(**{**common, "database_url": None})

    with pytest.raises(ValidationError, match="POSTGRES_DB"):
        create_settings(
            **{
                **common,
                "database_url": (
                    "postgresql+psycopg://datamind_ai_runtime:password@"
                    "localhost/datamind?sslmode=require"
                ),
            }
        )

    with pytest.raises(ValidationError, match="TLS"):
        create_settings(
            **{
                **common,
                "database_url": (
                    "postgresql+psycopg://datamind_ai_runtime:password@"
                    "localhost/DataMind"
                ),
            }
        )

    with pytest.raises(ValidationError, match="AMQPS"):
        create_settings(
            **{
                **common,
                "rabbitmq_url": "amqp://publisher:long-password@rabbitmq/%2F",
            }
        )

    with pytest.raises(ValidationError, match="bootstrap or Auth role"):
        create_settings(
            **{
                **common,
                "database_url": (
                    "postgresql+psycopg://datamind_auth_migrator:password@"
                    "localhost/DataMind?sslmode=require"
                ),
            }
        )

    with pytest.raises(ValidationError, match="placeholders"):
        create_settings(
            **{
                **common,
                "s3_secret_key": "replace_with_a_generated_secret",
            }
        )

    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        create_settings(
            **{
                **common,
                "cors_origins": "http://app.example.test",
            }
        )


def test_missing_silo_credentials_are_rejected():
    with pytest.raises(ValidationError):
        create_settings(s3_secret_key="")


def test_invalid_database_url_errors_do_not_expose_input():
    with pytest.raises(ValidationError) as error:
        create_settings(
            APP_ENV="test",
            database_url="private-database-password-is-not-a-url",
        )

    assert "private-database-password" not in str(error.value)


def test_rabbitmq_url_requires_dedicated_credentials():
    with pytest.raises(ValidationError, match="credentials"):
        create_settings(rabbitmq_url="amqp://rabbitmq/%2F")


def test_ai_runtime_uses_database_url_not_migration_url(monkeypatch):
    runtime_url = "postgresql+psycopg://ai:runtime@db/DataMind"
    monkeypatch.setenv("DATABASE_URL", runtime_url)
    monkeypatch.setenv("POSTGRES_DB", "DataMind")
    monkeypatch.setenv(
        "MIGRATION_DATABASE_URL",
        "postgresql+psycopg://migrator:migration@db/OtherDb",
    )

    settings = create_settings()

    assert settings.database_url.get_secret_value() == runtime_url
