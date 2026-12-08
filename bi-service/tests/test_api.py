from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.storage.client import StorageObjectNotFound

CSV_CONTENT = (
    "order_id,region,product,revenue,quantity,order_date\n"
    "1,North,Keyboard,10,1,2024-01-01\n"
    "2,South,Mouse,30,3,2024-02-01\n"
    "3,North,Mouse,20,2,2024-02-14\n"
    "4,South,Keyboard,15,1,2024-03-01\n"
).encode()


class FakeStorage:
    def __init__(self) -> None:
        self.objects = {
            ("datamind-datasets", "processed/sales-1/processed_dataset.csv"):
                CSV_CONTENT,
            ("datamind-datasets", "prepared/sales-1/prepared_dataset.csv"):
                CSV_CONTENT,
            ("datamind-datasets", "processed/empty/processed_dataset.csv"):
                b"region,revenue\n",
        }

    def download_bytes(
        self, bucket: str, object_key: str, max_bytes: int
    ) -> bytes:
        try:
            content = self.objects[(bucket, object_key)]
        except KeyError as error:
            raise StorageObjectNotFound(object_key) from error
        if len(content) > max_bytes:
            raise ValueError("Test fixture exceeds configured size.")
        return content


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    settings = Settings(
        data_dir=tmp_path,
        s3_bucket="datamind-datasets",
        processed_object_key_template=(
            "processed/{dataset_id}/processed_dataset.csv"
        ),
    )
    app = create_app(settings=settings, storage=FakeStorage())
    return TestClient(app)


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_frontend_origin_is_allowed_by_cors(client: TestClient) -> None:
    response = client.options(
        "/api/v1/datasets/register",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_register_and_get_overview(client: TestClient) -> None:
    registration = client.post(
        "/api/v1/datasets/register",
        json={"dataset_id": "sales-1", "metadata": {"source": "test"}},
    )
    assert registration.status_code == 201
    assert registration.json()["rows"] == 4
    assert registration.json()["object_key"] == (
        "processed/sales-1/processed_dataset.csv"
    )

    overview = client.get("/api/v1/datasets/sales-1/overview")
    assert overview.status_code == 200
    body = overview.json()
    assert body["row_count"] == 4
    assert body["column_count"] == 6
    assert body["numeric_statistics"]["revenue"]["sum"] == 75
    assert body["metadata"]["metadata"] == {"source": "test"}


def test_registration_accepts_explicit_storage_metadata(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/datasets/register",
        json={
            "dataset_id": "sales-1",
            "storage": {
                "bucket": "datamind-datasets",
                "object_key": "prepared/sales-1/prepared_dataset.csv",
            },
        },
    )

    assert response.status_code == 201
    assert response.json()["object_key"] == (
        "prepared/sales-1/prepared_dataset.csv"
    )


def test_kpis_aggregation_and_trends(client: TestClient) -> None:
    client.post("/api/v1/datasets/register", json={"dataset_id": "sales-1"})
    kpis = client.post(
        "/api/v1/datasets/sales-1/kpis",
        json={
            "definitions": [
                {"name": "revenue", "operation": "sum", "column": "revenue"},
                {"name": "orders", "operation": "count"},
            ]
        },
    )
    assert kpis.status_code == 200
    assert [row["value"] for row in kpis.json()["results"]] == [75, 4]

    aggregate = client.post(
        "/api/v1/datasets/sales-1/aggregate",
        json={
            "group_by": ["region"],
            "metrics": [
                {"name": "revenue", "operation": "sum", "column": "revenue"}
            ],
            "sort_by": "revenue",
        },
    )
    assert aggregate.status_code == 200
    assert aggregate.json()["results"][0] == {
        "region": "South",
        "revenue": 45,
    }

    trends = client.post(
        "/api/v1/datasets/sales-1/trends",
        json={
            "date_column": "order_date",
            "interval": "monthly",
            "metrics": [
                {"name": "revenue", "operation": "sum", "column": "revenue"}
            ],
        },
    )
    assert trends.status_code == 200
    assert trends.json()["results"][1]["revenue"] == 50


def test_report_and_empty_dataset(client: TestClient) -> None:
    client.post("/api/v1/datasets/register", json={"dataset_id": "sales-1"})
    report = client.get("/api/v1/datasets/sales-1/report")
    assert report.status_code == 200
    assert {
        row["name"] for row in report.json()["kpis"]
    } >= {"revenue_sum", "revenue_average"}
    assert report.json()["trends"][0]["date_column"] == "order_date"

    empty = client.post(
        "/api/v1/datasets/register", json={"dataset_id": "empty"}
    )
    assert empty.status_code == 201
    assert empty.json()["rows"] == 0
    overview = client.get("/api/v1/datasets/empty/overview")
    assert overview.status_code == 200
    assert overview.json()["row_count"] == 0


def test_missing_dataset_and_invalid_column(client: TestClient) -> None:
    missing = client.get("/api/v1/datasets/not-registered/overview")
    assert missing.status_code == 404

    missing_object = client.post(
        "/api/v1/datasets/register", json={"dataset_id": "missing"}
    )
    assert missing_object.status_code == 404

    client.post("/api/v1/datasets/register", json={"dataset_id": "sales-1"})
    response = client.post(
        "/api/v1/datasets/sales-1/kpis",
        json={
            "definitions": [
                {"name": "bad", "operation": "sum", "column": "missing"}
            ]
        },
    )
    assert response.status_code == 422
    assert "Unknown dataset column" in response.json()["detail"]


def test_unsupported_operation_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/datasets/sales-1/kpis",
        json={
            "definitions": [
                {"name": "prediction", "operation": "predict", "column": "revenue"}
            ]
        },
    )
    assert response.status_code == 422


def test_registration_rejects_unsafe_storage_key(client: TestClient) -> None:
    response = client.post(
        "/api/v1/datasets/register",
        json={
            "dataset_id": "sales-1",
            "storage": {
                "bucket": "datamind-datasets",
                "object_key": "../private.csv",
            },
        },
    )
    assert response.status_code == 422
