import io
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from minio.error import S3Error

from app.storage.minio_client import (
    MinioStorage,
    ObjectNotFound,
    PermanentStorageError,
    StorageUnavailable,
)


class FakeResponse(io.BytesIO):
    def release_conn(self):
        pass


class FakeMinio:
    def __init__(self, content=b"csv\n1\n"):
        self.content = content
        self.downloaded = None
        self.uploaded = None

    def stat_object(self, bucket, key):
        self.downloaded = (bucket, key)
        return SimpleNamespace(size=len(self.content))

    def get_object(self, bucket, key):
        return FakeResponse(self.content)

    def fput_object(self, bucket, key, path, content_type):
        self.uploaded = (bucket, key, Path(path).read_bytes(), content_type)


def storage_with_fake(content=b"csv\n1\n", max_size=100):
    storage = object.__new__(MinioStorage)
    storage.bucket = "datamind-datasets"
    storage.max_size_bytes = max_size
    storage.client = FakeMinio(content)
    return storage


def test_download_uses_event_bucket_and_key_and_uploads_output(tmp_path):
    storage = storage_with_fake()
    destination = tmp_path / "input.csv"
    storage.download_file("source-bucket", "prepared/input.csv", destination)
    assert destination.read_bytes() == b"csv\n1\n"
    assert storage.client.downloaded == ("source-bucket", "prepared/input.csv")

    assert storage.upload_file(destination, "gold/dataset/processed.csv")
    assert storage.client.uploaded == (
        "datamind-datasets",
        "gold/dataset/processed.csv",
        b"csv\n1\n",
        "text/csv",
    )


def test_download_rejects_oversized_object(tmp_path):
    storage = storage_with_fake(content=b"x" * 10, max_size=5)
    with pytest.raises(PermanentStorageError):
        storage.download_file("source", "key.csv", tmp_path / "input.csv")


def test_missing_input_object_is_reported_as_not_found(tmp_path):
    storage = storage_with_fake()
    storage.client.stat_object = lambda *_: (_ for _ in ()).throw(
        S3Error("NoSuchKey", "missing", "/key", None, None, Mock())
    )
    with pytest.raises(ObjectNotFound):
        storage.download_file("source", "missing.csv", tmp_path / "input.csv")


def test_transport_failure_is_retryable(tmp_path):
    storage = storage_with_fake()
    storage.client.stat_object = lambda *_: (_ for _ in ()).throw(
        OSError("network down")
    )
    with pytest.raises(StorageUnavailable):
        storage.download_file("source", "key.csv", tmp_path / "input.csv")
