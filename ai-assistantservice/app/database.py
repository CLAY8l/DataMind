from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings


def create_database_engine(database_url: str | None = None) -> Engine:
    configured_url = (
        settings.database_url.get_secret_value()
        if settings.database_url is not None
        else None
    )
    resolved_url = database_url if database_url is not None else configured_url
    if not resolved_url:
        raise RuntimeError("DATABASE_URL must be configured to access PostgreSQL")

    return create_engine(
        resolved_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=30,
    )


def create_session_factory(bind: Engine | None) -> sessionmaker[Session]:
    return sessionmaker(
        bind=bind,
        autoflush=False,
        expire_on_commit=False,
    )


engine: Engine | None = (
    create_database_engine(settings.database_url) if settings.database_url else None
)
SessionLocal = create_session_factory(engine)


def get_db() -> Generator[Session, None, None]:
    if engine is None:
        raise RuntimeError("DATABASE_URL must be configured to access PostgreSQL")

    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
