from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

import app.database as database
from app.config import Settings


def test_database_url_is_loaded_from_environment(monkeypatch):
    database_url = "postgresql+psycopg://test_user:test_password@localhost:5432/test_db"
    monkeypatch.setenv("DATABASE_URL", database_url)

    settings = Settings(
        _env_file=None,
        rabbitmq_url="amqp://test-user:test-password@localhost/%2F",
        s3_access_key="test-key",
        s3_secret_key="test-secret",
    )

    assert settings.database_url.get_secret_value() == database_url


def test_engine_uses_postgresql_pool_settings(monkeypatch):
    created = {}
    expected_engine = object()

    def fake_create_engine(url, **kwargs):
        created["url"] = url
        created["kwargs"] = kwargs
        return expected_engine

    monkeypatch.setattr(database, "create_engine", fake_create_engine)

    engine = database.create_database_engine(
        "postgresql+psycopg://test_user:test_password@localhost:5432/test_db"
    )

    assert engine is expected_engine
    assert created["url"] == (
        "postgresql+psycopg://test_user:test_password@localhost:5432/test_db"
    )
    assert created["kwargs"] == {
        "pool_pre_ping": True,
        "pool_size": 5,
        "max_overflow": 5,
        "pool_timeout": 30,
    }


def test_session_factory_binds_engine_without_autoflush_or_expiration():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    session_factory = database.create_session_factory(engine)

    assert session_factory.kw["bind"] is engine
    assert session_factory.kw["autoflush"] is False
    assert session_factory.kw["expire_on_commit"] is False

    engine.dispose()


def test_engine_requires_database_url(monkeypatch):
    monkeypatch.setattr(database, "settings", SimpleNamespace(database_url=None))

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        database.create_database_engine()


def test_session_closes_after_normal_use(monkeypatch):
    session = Mock()
    monkeypatch.setattr(database, "engine", object())
    monkeypatch.setattr(database, "SessionLocal", Mock(return_value=session))

    dependency = database.get_db()
    assert next(dependency) is session
    dependency.close()

    session.close.assert_called_once()
    session.rollback.assert_not_called()


def test_database_error_rolls_back_closes_and_propagates(monkeypatch):
    session = Mock()
    monkeypatch.setattr(database, "engine", object())
    monkeypatch.setattr(database, "SessionLocal", Mock(return_value=session))
    dependency = database.get_db()
    next(dependency)
    unavailable = OperationalError("SELECT 1", {}, OSError("connection unavailable"))

    with pytest.raises(OperationalError, match="connection unavailable"):
        dependency.throw(unavailable)

    session.rollback.assert_called_once()
    session.close.assert_called_once()


def test_session_dependency_requires_database_url(monkeypatch):
    session_factory = Mock()
    monkeypatch.setattr(database, "engine", None)
    monkeypatch.setattr(database, "SessionLocal", session_factory)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        next(database.get_db())

    session_factory.assert_not_called()
