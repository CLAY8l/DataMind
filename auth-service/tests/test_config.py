from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError
from sqlalchemy.engine import make_url

from app.config import Settings


def test_secret_configuration_is_masked_in_settings_representation():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://user:db-password@localhost/DataMind",
        jwt_secret="a-test-signing-secret-that-is-long-enough",
        smtp_password="smtp-secret-value",
    )

    assert isinstance(settings.database_url, SecretStr)
    assert isinstance(settings.jwt_secret, SecretStr)
    assert isinstance(settings.smtp_password, SecretStr)
    assert "db-password" not in repr(settings)
    assert "signing-secret" not in repr(settings)
    assert "smtp-secret-value" not in repr(settings)


def test_invalid_database_url_errors_do_not_expose_input():
    with pytest.raises(ValidationError) as error:
        Settings(
            _env_file=None,
            database_url="private-database-password-is-not-a-url",
            jwt_secret="a-test-signing-secret-that-is-long-enough",
        )

    assert "private-database-password" not in str(error.value)


def test_production_auth_settings_require_tls_and_secure_cookie():
    values = {
        "_env_file": None,
        "APP_ENV": "production",
        "POSTGRES_DB": "DataMind",
        "database_url": (
            "postgresql+psycopg://datamind_auth_runtime:password@db/DataMind"
            "?sslmode=verify-full"
        ),
        "jwt_secret": "a-test-signing-secret-that-is-long-enough",
        "refresh_cookie_secure": True,
        "frontend_base_url": "https://app.example.test",
        "cors_origins": ["https://app.example.test"],
    }

    assert Settings(**values).environment == "production"

    with pytest.raises(ValidationError, match="REFRESH_COOKIE_SECURE"):
        Settings(**{**values, "refresh_cookie_secure": False})

    with pytest.raises(ValidationError, match="TLS"):
        Settings(
            **{
                **values,
                "database_url": (
                    "postgresql+psycopg://datamind_auth_runtime:password@"
                    "db/DataMind"
                ),
            }
        )

    with pytest.raises(ValidationError, match="POSTGRES_DB"):
        Settings(
            **{
                **values,
                "database_url": (
                    "postgresql+psycopg://datamind_auth_runtime:password@"
                    "db/datamind?sslmode=verify-full"
                ),
            }
        )

    with pytest.raises(ValidationError, match="bootstrap or migration"):
        Settings(
            **{
                **values,
                "database_url": (
                    "postgresql+psycopg://datamind_auth_migrator:password@"
                    "db/DataMind?sslmode=verify-full"
                ),
            }
        )

    with pytest.raises(ValidationError, match="placeholders"):
        Settings(
            **{
                **values,
                "jwt_secret": "replace_with_a_random_secret_at_least_32_chars",
            }
        )

    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        Settings(**{**values, "cors_origins": ["http://app.example.test"]})

    with pytest.raises(ValidationError, match="SMTP_STARTTLS"):
        Settings(
            **{
                **values,
                "smtp_host": "smtp.example.test",
                "smtp_starttls": False,
            }
        )


def test_existing_mixed_case_database_is_shared_across_configuration():
    repository_root = Path(__file__).resolve().parents[2]
    infrastructure_env = (
        repository_root / "infrastructure" / ".env.example"
    ).read_text(encoding="utf-8")
    auth_env = (repository_root / "auth-service" / ".env.example").read_text(
        encoding="utf-8"
    )
    ai_env = (
        repository_root / "ai-assistantservice" / ".env.example"
    ).read_text(encoding="utf-8")
    compose = (
        repository_root / "infrastructure" / "docker-compose.yml"
    ).read_text(encoding="utf-8")
    roles_sql = (
        repository_root
        / "infrastructure"
        / "postgres"
        / "least-privilege-roles.sql"
    ).read_text(encoding="utf-8")
    grants_sql = (
        repository_root
        / "infrastructure"
        / "postgres"
        / "least-privilege-grants.sql"
    ).read_text(encoding="utf-8")

    assert "POSTGRES_DB=DataMind" in infrastructure_env
    assert "POSTGRES_DB=DataMind" in auth_env
    assert "POSTGRES_DB=DataMind" in ai_env
    assert "localhost:5432/DataMind" in auth_env
    assert "localhost:5432/DataMind" in ai_env
    assert "POSTGRES_DB: ${POSTGRES_DB:?Set POSTGRES_DB}" in compose
    assert "POSTGRES_DB: ${POSTGRES_DB:?Set POSTGRES_DB}" in compose.split(
        "auth-service:"
    )[1].split("# Message broker")[0]
    assert "postgres:5432/${POSTGRES_DB}" in compose
    assert make_url(
        "postgresql+psycopg://user:password@localhost:5432/DataMind"
    ).database == "DataMind"
    for sql in (roles_sql, grants_sql):
        assert "current_setting('datamind.provisioning_database')" in sql
        assert ":'database_name'" in sql
        assert "'datamind_auth'" not in sql
    assert 'GRANT CONNECT ON DATABASE :"database_name"' in roles_sql


def test_auth_container_does_not_run_migrations_at_startup():
    dockerfile = (
        Path(__file__).resolve().parents[1] / "Dockerfile"
    ).read_text(encoding="utf-8")

    assert "alembic upgrade" not in dockerfile
    assert 'CMD ["uvicorn", "app.main:app"' in dockerfile
