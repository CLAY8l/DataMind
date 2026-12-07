from io import BytesIO
from pathlib import Path

import pytest

from app.core.config import Settings
from app.storage.client import DatasetTooLargeError, MinioStorageClient


class FakeResponse:
    def __init__(self, content: bytes):
        self.stream = BytesIO(content)
        self.closed = False
        self.released = False

    def read(self, size: int) -> bytes:
        return self.stream.read(size)

    def close(self) -> None:
        self.closed = True

    def release_conn(self) -> None:
        self.released = True


class FakeMinio:
    def __init__(self, response: FakeResponse):
        self.response = response

    def get_object(self, _bucket: str, _object_key: str) -> FakeResponse:
        return self.response


def test_download_reads_and_releases_object() -> None:
    response = FakeResponse(b"data")
    storage = MinioStorageClient(
        settings=Settings(data_dir=Path("data")),
        client=FakeMinio(response),
    )

    content = storage.download_bytes("bucket", "object.csv", max_bytes=4)

    assert content == b"data"
    assert response.closed
    assert response.released


def test_download_enforces_size_limit_and_releases_object() -> None:
    response = FakeResponse(b"too large")
    storage = MinioStorageClient(
        settings=Settings(data_dir=Path("data")),
        client=FakeMinio(response),
    )

    with pytest.raises(DatasetTooLargeError):
        storage.download_bytes("bucket", "object.csv", max_bytes=4)

    assert response.closed
    assert response.released
