from collections.abc import Callable

import httpx
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

import app.main as main
from app.api.dependencies.auth import get_current_user_id
from app.config import Settings


VALID_USER_ID = "c9f49e26-8c31-4ca4-a4f6-f4ea2bb21916"


def create_test_app(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[httpx.Request], httpx.Response],
) -> FastAPI:
    def create_mock_auth_client() -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url="http://auth-service.test",
            transport=httpx.MockTransport(handler),
            timeout=1,
        )

    monkeypatch.setattr(main, "create_auth_service_client", create_mock_auth_client)
    test_app = FastAPI(lifespan=main.lifespan)

    @test_app.get("/protected")
    async def protected(user_id: str = Depends(get_current_user_id)):
        return {"user_id": user_id}

    return test_app


def request_protected(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[httpx.Request], httpx.Response],
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    test_app = create_test_app(monkeypatch, handler)
    with TestClient(test_app) as client:
        return client.get("/protected", headers=headers)


def success_response(user_id: str = VALID_USER_ID) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": user_id,
            "full_name": "Test User",
            "email": "test@example.com",
        },
    )


def test_auth_service_configuration_from_environment(monkeypatch):
    monkeypatch.setenv("AUTH_SERVICE_BASE_URL", "http://auth-service:8001")
    monkeypatch.setenv("AUTH_SERVICE_TIMEOUT", "2.5")

    settings = Settings(
        _env_file=None,
        rabbitmq_url="amqp://test-user:test-password@localhost/%2F",
        s3_access_key="test",
        s3_secret_key="test-secret",
    )

    assert settings.auth_service_base_url == "http://auth-service:8001"
    assert settings.auth_service_timeout == 2.5


def test_auth_service_configuration_defaults_to_local_auth(monkeypatch):
    monkeypatch.delenv("AUTH_SERVICE_BASE_URL", raising=False)
    monkeypatch.delenv("AUTH_SERVICE_TIMEOUT", raising=False)

    settings = Settings(
        _env_file=None,
        rabbitmq_url="amqp://test-user:test-password@localhost/%2F",
        s3_access_key="test",
        s3_secret_key="test-secret",
    )

    assert settings.auth_service_base_url == "http://localhost:8001"
    assert settings.auth_service_timeout == 5.0


@pytest.mark.parametrize(
    "headers",
    [None, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}],
)
def test_missing_or_malformed_authorization_returns_401(monkeypatch, headers):
    upstream_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        upstream_requests.append(request)
        return success_response()

    response = request_protected(monkeypatch, handler, headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert upstream_requests == []


@pytest.mark.parametrize("token", ["not-a-jwt", "expired-token"])
def test_auth_401_is_returned_for_invalid_or_expired_token(monkeypatch, token):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "Auth response is not exposed"})

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Access token is invalid or expired."


def test_success_returns_verified_id_and_forwards_original_header(monkeypatch):
    original_authorization = "Bearer original-token-value"
    captured_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        return success_response()

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": original_authorization},
    )

    assert response.status_code == 200
    assert response.json() == {"user_id": VALID_USER_ID}
    assert len(captured_requests) == 1
    assert captured_requests[0].url.path == "/api/v1/auth/me"
    assert captured_requests[0].headers["Authorization"] == original_authorization


def test_auth_service_timeout_returns_503(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": "Bearer access-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication service is unavailable."


def test_auth_service_connection_failure_returns_503(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": "Bearer access-token"},
    )

    assert response.status_code == 503


def test_auth_service_5xx_returns_503(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "internal upstream detail"})

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": "Bearer access-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication service is unavailable."


def test_malformed_success_response_returns_503(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": "Bearer access-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Authentication service returned an invalid response."
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"id": VALID_USER_ID},
        {"id": ""},
        {"id": "not-a-uuid"},
        {"id": 123},
    ],
)
def test_missing_or_invalid_user_id_returns_503(monkeypatch, payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    response = request_protected(
        monkeypatch,
        handler,
        {"Authorization": "Bearer access-token"},
    )

    assert response.status_code == 503


def test_main_lifespan_closes_auth_client_and_health_remains_available():
    with TestClient(main.app) as client:
        auth_client = main.app.state.auth_service_client

        assert isinstance(auth_client, httpx.AsyncClient)
        assert not auth_client.is_closed
        assert client.get("/health").json()["status"] == "healthy"

    assert auth_client.is_closed
