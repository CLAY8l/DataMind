from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from minio.error import S3Error

import app.storage.object_storage as object_storage


def test_storage_uses_bounded_http_client_and_preprovisioned_bucket(monkeypatch, tmp_path):
    http_client = Mock()
    minio_client = Mock()
    constructor = {}
    pool_parameters = {}

    def create_pool(**kwargs):
        pool_parameters.update(kwargs)
        return http_client

    monkeypatch.setattr(object_storage, "PoolManager", create_pool)

    def create_minio(**kwargs):
        constructor.update(kwargs)
        return minio_client

    monkeypatch.setattr(object_storage, "Minio", create_minio)
    monkeypatch.setattr(
        object_storage,
        "settings",
        SimpleNamespace(
            s3_bucket="private-datasets",
            s3_endpoint="silo:9000",
            s3_access_key=SimpleNamespace(get_secret_value=lambda: "app-key"),
            s3_secret_key=SimpleNamespace(get_secret_value=lambda: "app-secret"),
            s3_secure=True,
            s3_connect_timeout_seconds=2,
            s3_read_timeout_seconds=8,
        ),
    )

    client = object_storage.ObjectStorageClient()
    file_path = tmp_path / "prepared.csv"
    file_path.write_text("value\n1\n", encoding="utf-8")
    key = "prepared/dataset-1/prepared_dataset.csv"

    assert client.upload_file(str(file_path), key) == key
    assert constructor["http_client"] is http_client
    assert constructor["secure"] is True
    assert pool_parameters["timeout"].connect_timeout == 2
    assert pool_parameters["timeout"].read_timeout == 8
    assert pool_parameters["retries"].total == 0
    minio_client.fput_object.assert_called_once_with(
        bucket_name="private-datasets",
        object_name=key,
        file_path=str(file_path),
        content_type="text/csv",
    )
    minio_client.bucket_exists.assert_not_called()
    minio_client.make_bucket.assert_not_called()


def test_storage_upload_failure_is_propagated(monkeypatch, tmp_path):
    http_client = Mock()
    minio_client = Mock()
    minio_client.fput_object.side_effect = TimeoutError("Silo timed out")
    monkeypatch.setattr(object_storage, "PoolManager", lambda **_kwargs: http_client)
    monkeypatch.setattr(object_storage, "Minio", lambda **_kwargs: minio_client)
    monkeypatch.setattr(
        object_storage,
        "settings",
        SimpleNamespace(
            s3_bucket="private-datasets",
            s3_endpoint="silo:9000",
            s3_access_key=SimpleNamespace(get_secret_value=lambda: "app-key"),
            s3_secret_key=SimpleNamespace(get_secret_value=lambda: "app-secret"),
            s3_secure=False,
            s3_connect_timeout_seconds=2,
            s3_read_timeout_seconds=8,
        ),
    )
    client = object_storage.ObjectStorageClient()
    file_path = tmp_path / "prepared.csv"
    file_path.write_text("value\n1\n", encoding="utf-8")

    with pytest.raises(TimeoutError, match="Silo timed out"):
        client.upload_file(str(file_path), "prepared/dataset-1/prepared_dataset.csv")
    client.close()
    http_client.clear.assert_called_once()


def test_missing_bucket_error_does_not_attempt_bucket_administration(
    monkeypatch, tmp_path
):
    http_client = Mock()
    minio_client = Mock()
    minio_client.fput_object.side_effect = S3Error(
        None, "NoSuchBucket", "missing", "resource", "request", "host"
    )
    monkeypatch.setattr(object_storage, "PoolManager", lambda **_kwargs: http_client)
    monkeypatch.setattr(object_storage, "Minio", lambda **_kwargs: minio_client)
    monkeypatch.setattr(
        object_storage,
        "settings",
        SimpleNamespace(
            s3_bucket="private-datasets",
            s3_endpoint="silo:9000",
            s3_access_key=SimpleNamespace(get_secret_value=lambda: "app-key"),
            s3_secret_key=SimpleNamespace(get_secret_value=lambda: "app-secret"),
            s3_secure=False,
            s3_connect_timeout_seconds=2,
            s3_read_timeout_seconds=8,
        ),
    )
    client = object_storage.ObjectStorageClient()
    file_path = tmp_path / "prepared.csv"
    file_path.write_text("value\n1\n", encoding="utf-8")

    with pytest.raises(RuntimeError, match="bucket has not been provisioned"):
        client.upload_file(str(file_path), "prepared/dataset-1/prepared_dataset.csv")

    minio_client.bucket_exists.assert_not_called()
    minio_client.make_bucket.assert_not_called()
