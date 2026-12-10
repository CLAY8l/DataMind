from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user_id
from app.api.routes import dataset_access
from app.api.routes.dataset_access import router
from app.database import get_db


class FakeDatasetRepository:
    owner_by_dataset = {"dataset-1": "owner-1"}

    def __init__(self, _db):
        pass

    def get_owned(self, dataset_id, owner_id):
        if self.owner_by_dataset.get(dataset_id) == owner_id:
            return SimpleNamespace(id=dataset_id)
        return None


@pytest.fixture
def access_client(monkeypatch):
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_current_user_id] = lambda: "owner-1"
    app.dependency_overrides[get_db] = lambda: object()
    monkeypatch.setattr(
        dataset_access, "DatasetRepository", FakeDatasetRepository
    )
    return TestClient(app)


def test_dataset_access_check_allows_the_owner(access_client):
    response = access_client.get("/api/v1/datasets/dataset-1/access")

    assert response.status_code == 204
    assert response.content == b""


def test_dataset_access_check_denies_other_users_and_unknown_ids(
    access_client, monkeypatch
):
    class OtherOwnerRepository(FakeDatasetRepository):
        owner_by_dataset = {"dataset-1": "owner-2"}

    monkeypatch.setattr(
        dataset_access, "DatasetRepository", OtherOwnerRepository
    )
    response = access_client.get("/api/v1/datasets/dataset-1/access")

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have access to this dataset."
    )


def test_dataset_access_check_requires_authentication(monkeypatch):
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    monkeypatch.setattr(
        dataset_access, "DatasetRepository", FakeDatasetRepository
    )

    response = TestClient(app).get("/api/v1/datasets/dataset-1/access")

    assert response.status_code == 401
