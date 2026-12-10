from copy import deepcopy

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from app.api.routes.pipelines import router
from app.config import parse_cors_origins
from app.integrations.ai_client import (
    AIAccessDenied,
    AIAuthenticationError,
    AIServiceUnavailable,
)
from app.storage.minio_client import PermanentStorageError, StorageUnavailable


class FakeStorage:
    def __init__(self, manifest=None, error=None):
        self.manifest = manifest
        self.error = error
        self.keys = []

    def read_json(self, key):
        self.keys.append(key)
        if self.error:
            raise self.error
        return deepcopy(self.manifest)


class FakeAIClient:
    def __init__(self, error=None):
        self.error = error
        self.authorized = []

    async def authorize_dataset(self, dataset_id, authorization):
        self.authorized.append((dataset_id, authorization))
        if self.error:
            raise self.error


def make_client(manifest=None, storage_error=None, ai_error=None):
    app = FastAPI()
    app.include_router(router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=parse_cors_origins("http://localhost:5173"),
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )
    app.state.storage = FakeStorage(manifest, storage_error)
    app.state.ai_client = FakeAIClient(ai_error)
    return TestClient(app)


def processing_manifest():
    return {
        "dataset_id": "dataset-1",
        "status": "processing",
        "stage": "silver",
        "file_name": "orders.csv",
        "event_id": "3d1c8323-ec15-4f2e-8aca-39e34d13e915",
        "started_at": "2026-12-10T10:00:00Z",
        "prepared_rows": 12,
        "prepared_columns": 4,
        "quality": {
            "input_rows": 12,
            "clean_rows": 10,
            "quarantined_rows": 2,
        },
    }


@pytest.mark.parametrize(
    ("status", "fields"),
    [
        ("processing", {"stage": "silver", "quality": {"clean_rows": 10}}),
        ("completed", {"stage": "bi_registered", "completed_at": "2026-12-10T10:02:00Z"}),
        ("failed", {"stage": "gold", "failed_at": "2026-12-10T10:01:00Z", "error": "Processing rejected."}),
    ],
)
def test_status_endpoint_returns_actual_manifest_for_each_status(status, fields):
    manifest = {
        "dataset_id": "dataset-1",
        "status": status,
        "started_at": "2026-12-10T10:00:00Z",
        **fields,
    }
    client = make_client(manifest=manifest)

    response = client.get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 200
    assert response.json()["dataset_id"] == "dataset-1"
    assert response.json()["status"] == status
    assert client.app.state.storage.keys == ["etl/dataset-1/manifest.json"]
    assert client.app.state.ai_client.authorized == [
        ("dataset-1", "Bearer user-access-token")
    ]


def test_status_endpoint_accepts_older_manifest_without_optional_fields():
    client = make_client(
        manifest={"dataset_id": "dataset-1", "status": "completed"}
    )

    response = client.get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "dataset_id": "dataset-1",
        "status": "completed",
    }


def test_status_endpoint_returns_404_for_missing_manifest():
    response = make_client().get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "No execution manifest was found for this dataset."
    )


def test_status_endpoint_rejects_invalid_dataset_id():
    client = make_client(manifest=processing_manifest())

    response = client.get(
        "/api/v1/pipelines/bad%20id",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 422
    assert client.app.state.ai_client.authorized == []
    assert client.app.state.storage.keys == []


def test_status_endpoint_requires_authentication():
    response = make_client().get("/api/v1/pipelines/dataset-1")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("error", "expected_status"),
    [
        (AIAuthenticationError(), 401),
        (AIAccessDenied(), 403),
        (AIServiceUnavailable(), 503),
    ],
)
def test_status_endpoint_maps_authentication_and_ownership_errors(
    error, expected_status
):
    client = make_client(ai_error=error)

    response = client.get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == expected_status
    assert client.app.state.storage.keys == []


def test_status_endpoint_reports_silo_unavailable():
    response = make_client(storage_error=StorageUnavailable()).get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Execution status storage is temporarily unavailable."
    )


@pytest.mark.parametrize(
    "storage_error",
    [
        PermanentStorageError("Stored ETL metadata is invalid"),
        None,
    ],
)
def test_status_endpoint_rejects_malformed_manifests(storage_error):
    manifest = {"dataset_id": "dataset-1", "status": "queued"}
    client = make_client(
        manifest=manifest if storage_error is None else None,
        storage_error=storage_error,
    )

    response = client.get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The stored execution manifest is invalid."
    )


def test_status_endpoint_rejects_manifest_for_another_dataset():
    response = make_client(
        manifest={"dataset_id": "dataset-2", "status": "completed"}
    ).get(
        "/api/v1/pipelines/dataset-1",
        headers={"Authorization": "Bearer user-access-token"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The stored execution manifest is invalid."
    )


def test_status_endpoint_supports_browser_cors_preflight():
    response = make_client().options(
        "/api/v1/pipelines/dataset-1",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )
    assert "authorization" in response.headers["access-control-allow-headers"].lower()


def test_status_endpoint_does_not_allow_unconfigured_cors_origins():
    response = make_client().options(
        "/api/v1/pipelines/dataset-1",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_configuration_requires_explicit_origins():
    assert parse_cors_origins(
        "http://localhost:5173,https://app.example.test"
    ) == ["http://localhost:5173", "https://app.example.test"]
    with pytest.raises(ValueError):
        parse_cors_origins("*")
