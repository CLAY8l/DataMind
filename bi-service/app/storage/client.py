from typing import Protocol

from minio import Minio
from minio.error import MinioException, S3Error
from urllib3.exceptions import HTTPError

from app.core.config import Settings


class StorageObjectNotFound(Exception):
    """Raised when an object or bucket does not exist in Silo."""


class StorageError(Exception):
    """Raised when Silo cannot return the requested object."""


class DatasetTooLargeError(Exception):
    """Raised when an object exceeds the configured download limit."""


class ObjectStorage(Protocol):
    def download_bytes(
        self, bucket: str, object_key: str, max_bytes: int
    ) -> bytes: ...


class MinioStorageClient:
    def __init__(self, settings: Settings, client: Minio | None = None):
        self.client = client or Minio(
            endpoint=settings.s3_endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            secure=settings.s3_secure,
        )

    def download_bytes(
        self, bucket: str, object_key: str, max_bytes: int
    ) -> bytes:
        try:
            response = self.client.get_object(bucket, object_key)
            try:
                chunks: list[bytes] = []
                bytes_read = 0
                while True:
                    chunk = response.read(min(1024 * 1024, max_bytes + 1 - bytes_read))
                    if not chunk:
                        break
                    bytes_read += len(chunk)
                    if bytes_read > max_bytes:
                        raise DatasetTooLargeError(
                            f"Dataset exceeds the {max_bytes}-byte download limit"
                        )
                    chunks.append(chunk)
                return b"".join(chunks)
            finally:
                response.close()
                response.release_conn()
        except S3Error as error:
            if error.code in {"NoSuchBucket", "NoSuchKey", "NoSuchObject"}:
                raise StorageObjectNotFound(
                    f"Storage object not found: {bucket}/{object_key}"
                ) from error
            raise StorageError("Silo rejected the object download") from error
        except (MinioException, HTTPError) as error:
            raise StorageError("Unable to download dataset from Silo") from error
