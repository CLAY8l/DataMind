from collections.abc import Generator
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings, get_settings
from app.database import Base, get_db
from app.main import app
from app.models import PasswordResetToken, User
from app.security import hash_password, hash_token, verify_password

engine = create_engine(
    "sqlite+pysqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_test_db() -> Generator[Session, None, None]:
    with TestingSession() as session:
        yield session


def test_register_login_refresh_and_logout() -> None:
    Base.metadata.create_all(engine)
    test_settings = Settings(
        database_url="sqlite+pysqlite://",
        jwt_secret="test-secret-that-is-long-enough-for-unit-tests-only",
        refresh_cookie_secure=False,
        smtp_host="smtp.invalid",
        smtp_from="no-reply@example.com",
    )
    app.dependency_overrides[get_db] = get_test_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    try:
        with TestClient(app) as client:
            registered = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Ada Lovelace",
                    "email": "Ada@example.com",
                    "password": "secure-password-123",
                },
            )
            assert registered.status_code == 201
            assert registered.json()["user"]["email"] == "ada@example.com"
            assert "datamind_refresh" in client.cookies
            assert "httponly" in registered.headers["set-cookie"].lower()
            with TestingSession() as session:
                user = session.get(User, registered.json()["user"]["id"])
                assert user is not None
                assert user.password_hash.startswith("$argon2id$")

            access_token = registered.json()["access_token"]
            assert client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            ).status_code == 200

            rotated = client.post("/api/v1/auth/refresh")
            assert rotated.status_code == 200
            assert rotated.json()["access_token"] != access_token

            logged_out = client.post("/api/v1/auth/logout")
            assert logged_out.status_code == 204
            assert client.post("/api/v1/auth/refresh").status_code == 401
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)


def test_register_rejects_duplicate_email_and_short_password() -> None:
    Base.metadata.create_all(engine)
    test_settings = Settings(
        database_url="sqlite+pysqlite://",
        jwt_secret="test-secret-that-is-long-enough-for-unit-tests-only",
        refresh_cookie_secure=False,
    )
    app.dependency_overrides[get_db] = get_test_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "password": "secure-password-123",
    }
    try:
        with TestClient(app) as client:
            assert client.post("/api/v1/auth/register", json=payload).status_code == 201
            duplicate = {**payload, "email": "ADA@example.com"}
            assert client.post("/api/v1/auth/register", json=duplicate).status_code == 409
            weak = {**payload, "email": "other@example.com", "password": "short"}
            assert client.post("/api/v1/auth/register", json=weak).status_code == 422
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)


def test_password_reset_updates_hash_and_revokes_refresh_sessions() -> None:
    Base.metadata.create_all(engine)
    test_settings = Settings(
        database_url="sqlite+pysqlite://",
        jwt_secret="test-secret-that-is-long-enough-for-unit-tests-only",
        refresh_cookie_secure=False,
    )
    app.dependency_overrides[get_db] = get_test_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    raw_token = "one-time-reset-token-with-enough-entropy-123456"

    try:
        with TestClient(app) as client:
            registered = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Ada Lovelace",
                    "email": "ada@example.com",
                    "password": "secure-password-123",
                },
            )
            user_id = registered.json()["user"]["id"]
            with TestingSession() as session:
                registered_user = session.get(User, user_id)
                assert registered_user is not None
                original_hash = registered_user.password_hash

            now = datetime.now(timezone.utc)
            with TestingSession() as session:
                session.add(
                    PasswordResetToken(
                        user_id=user_id,
                        token_hash=hash_token(raw_token),
                        created_at=now,
                        expires_at=now + timedelta(minutes=10),
                    )
                )
                session.commit()

            reset = client.post(
                "/api/v1/auth/reset-password",
                json={
                    "token": raw_token,
                    "new_password": "updated-password-456",
                },
            )
            assert reset.status_code == 204
            with TestingSession() as session:
                user = session.get(User, user_id)
                assert user is not None
                assert user.password_hash != original_hash
                assert verify_password("updated-password-456", user.password_hash)
            assert client.post("/api/v1/auth/refresh").status_code == 401
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
