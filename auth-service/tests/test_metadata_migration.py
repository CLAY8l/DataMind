from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.metadata_models import Dataset


def test_migration_rejects_auth_runtime_database_credentials(
    monkeypatch,
):
    database_url = (
        "postgresql+psycopg://datamind_auth_runtime:private-password@"
        "localhost/DataMind"
    )
    monkeypatch.setenv("MIGRATION_DATABASE_URL", database_url)
    monkeypatch.setenv("POSTGRES_DB", "DataMind")
    service_dir = Path(__file__).resolve().parents[1]
    config = Config(str(service_dir / "alembic.ini"))
    config.set_main_option("script_location", str(service_dir / "migrations"))

    try:
        command.upgrade(config, "head")
    except RuntimeError as error:
        assert "datamind_auth_migrator" in str(error)
        assert "private-password" not in str(error)
    else:
        raise AssertionError("Migrations accepted Auth runtime credentials.")


def test_migration_requires_matching_mixed_case_database_name(monkeypatch):
    monkeypatch.setenv(
        "MIGRATION_DATABASE_URL",
        "postgresql+psycopg://datamind_auth_migrator:private-password@"
        "localhost/datamind",
    )
    monkeypatch.setenv("POSTGRES_DB", "DataMind")
    service_dir = Path(__file__).resolve().parents[1]
    config = Config(str(service_dir / "alembic.ini"))
    config.set_main_option("script_location", str(service_dir / "migrations"))

    try:
        command.upgrade(config, "head")
    except RuntimeError as error:
        assert "match POSTGRES_DB exactly" in str(error)
        assert "private-password" not in str(error)
    else:
        raise AssertionError("Migrations accepted a database-name mismatch.")


def test_metadata_migration_upgrade_and_downgrade_preserve_auth_data(
    tmp_path, monkeypatch
):
    database_path = tmp_path / "migration.sqlite"
    migration_database_url = f"sqlite+pysqlite:///{database_path}"
    runtime_database_path = tmp_path / "runtime.sqlite"
    runtime_database_url = f"sqlite+pysqlite:///{runtime_database_path}"
    monkeypatch.setenv("DATABASE_URL", runtime_database_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", migration_database_url)
    monkeypatch.setenv("POSTGRES_DB", "DataMind")
    monkeypatch.setenv(
        "JWT_SECRET", "test-secret-that-is-long-enough-for-unit-tests-only"
    )

    service_dir = Path(__file__).resolve().parents[1]
    config = Config(str(service_dir / "alembic.ini"))
    config.set_main_option("script_location", str(service_dir / "migrations"))
    engine = create_engine(migration_database_url)
    runtime_engine = create_engine(runtime_database_url)

    user_id = str(uuid4())
    timestamp = "2026-01-01T00:00:00+00:00"
    try:
        command.upgrade(config, "0001_create_auth_tables")
        assert not inspect(runtime_engine).get_table_names()
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users "
                    "(id, full_name, email, password_hash, created_at) "
                    "VALUES (:id, :name, :email, :password_hash, :created_at)"
                ),
                {
                    "id": user_id,
                    "name": "Existing User",
                    "email": "existing@example.com",
                    "password_hash": "existing-hash",
                    "created_at": timestamp,
                },
            )
            connection.execute(
                text(
                    "INSERT INTO refresh_sessions "
                    "(id, user_id, token_hash, expires_at, created_at) "
                    "VALUES (:id, :user_id, :token_hash, :expires_at, :created_at)"
                ),
                {
                    "id": str(uuid4()),
                    "user_id": user_id,
                    "token_hash": "a" * 64,
                    "expires_at": timestamp,
                    "created_at": timestamp,
                },
            )
            connection.execute(
                text(
                    "INSERT INTO password_reset_tokens "
                    "(id, user_id, token_hash, expires_at, created_at) "
                    "VALUES (:id, :user_id, :token_hash, :expires_at, :created_at)"
                ),
                {
                    "id": str(uuid4()),
                    "user_id": user_id,
                    "token_hash": "b" * 64,
                    "expires_at": timestamp,
                    "created_at": timestamp,
                },
            )

        command.upgrade(config, "head")
        assert not inspect(runtime_engine).get_table_names()
        tables = set(inspect(engine).get_table_names())
        assert {
            "users",
            "refresh_sessions",
            "password_reset_tokens",
            "datasets",
            "conversations",
            "messages",
            "processing_jobs",
        } <= tables
        inspector = inspect(engine)
        assert {
            "id",
            "user_id",
            "name",
            "original_filename",
            "file_format",
            "file_size",
            "row_count",
            "column_count",
            "description",
            "storage_provider",
            "storage_bucket",
            "original_object_key",
            "prepared_object_key",
            "processed_object_key",
            "analysis_result",
            "upload_status",
            "analysis_status",
            "created_at",
            "updated_at",
        } <= {column["name"] for column in inspector.get_columns("datasets")}
        dataset_fks = inspector.get_foreign_keys("datasets")
        assert any(
            fk["referred_table"] == "users"
            and fk["constrained_columns"] == ["user_id"]
            for fk in dataset_fks
        )
        conversation_fks = inspector.get_foreign_keys("conversations")
        assert any(
            fk["referred_table"] == "datasets"
            and fk["constrained_columns"] == ["user_id", "dataset_id"]
            and fk["referred_columns"] == ["user_id", "id"]
            for fk in conversation_fks
        )
        assert any(
            fk["referred_table"] == "users"
            and fk["constrained_columns"] == ["user_id"]
            for fk in conversation_fks
        )
        assert any(
            fk["referred_table"] == "conversations"
            for fk in inspector.get_foreign_keys("messages")
        )
        assert any(
            fk["referred_table"] == "datasets"
            for fk in inspector.get_foreign_keys("processing_jobs")
        )
        assert {
            "ix_datasets_user_id",
            "ix_conversations_user_id",
            "ix_conversations_dataset_id",
            "ix_messages_conversation_id",
            "ix_processing_jobs_dataset_id",
            "ix_processing_jobs_service_status",
        } <= {
            index["name"]
            for table in (
                "datasets",
                "conversations",
                "messages",
                "processing_jobs",
            )
            for index in inspector.get_indexes(table)
        }

        analysis_payload = {
            "dataset_profile": {
                "dataset_overview": {"total_rows": 12, "total_columns": 2}
            },
            "recommended_kpis": [{"id": "total_revenue", "priority": "high"}],
        }
        with Session(engine) as session:
            dataset = Dataset(
                user_id=user_id,
                name="Persisted analysis",
                original_filename="analysis.csv",
                file_format="csv",
                file_size=64,
                storage_bucket="datamind-datasets",
                original_object_key="original/test/analysis.csv",
                analysis_result=analysis_payload,
            )
            session.add(dataset)
            session.commit()
            dataset_id = dataset.id

        with Session(engine) as session:
            stored_dataset = session.get(Dataset, dataset_id)
            assert stored_dataset is not None
            assert stored_dataset.analysis_result == analysis_payload

        command.downgrade(config, "0002_create_metadata_tables")
        inspector = inspect(engine)
        downgraded_tables = set(inspector.get_table_names())
        assert {
            "users",
            "refresh_sessions",
            "password_reset_tokens",
            "datasets",
            "conversations",
            "messages",
            "processing_jobs",
        } <= downgraded_tables
        assert "analysis_result" not in {
            column["name"] for column in inspector.get_columns("datasets")
        }
        assert any(
            fk["referred_table"] == "users"
            for fk in inspector.get_foreign_keys("datasets")
        )
        assert any(
            fk["referred_table"] == "datasets"
            for fk in inspector.get_foreign_keys("conversations")
        )

        command.downgrade(config, "0001_create_auth_tables")
        downgraded_tables = set(inspect(engine).get_table_names())
        assert {"users", "refresh_sessions", "password_reset_tokens"} <= downgraded_tables
        assert not {
            "datasets",
            "conversations",
            "messages",
            "processing_jobs",
        } & downgraded_tables

        with engine.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM users")) == 1
            assert connection.scalar(text("SELECT count(*) FROM refresh_sessions")) == 1
            assert (
                connection.scalar(text("SELECT count(*) FROM password_reset_tokens"))
                == 1
            )
    finally:
        engine.dispose()
        assert not inspect(runtime_engine).get_table_names()
        runtime_engine.dispose()
