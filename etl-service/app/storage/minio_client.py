import json
import logging
from io import BytesIO
from pathlib import Path

from minio import Minio
from minio.error import S3Error
from urllib3 import PoolManager, Timeout
from urllib3.util.retry import Retry

from app.config import Settings

logger = logging.getLogger(__name__)
_MAX_METADATA_BYTES = 16 * 1024 * 1024


class StorageError(Exception):
    pass


class StorageUnavailable(StorageError):
    pass


class ObjectNotFound(StorageError):
    pass


class PermanentStorageError(StorageError):
    pass


class MinioStorage:
    def __init__(self, settings: Settings):
        self.bucket = settings.minio_bucket
        self._http = PoolManager(
            timeout=Timeout(
                connect=settings.minio_connect_timeout_seconds,
                read=settings.minio_read_timeout_seconds,
            ),
            retries=Retry(total=0),
        )
        self.client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key.get_secret_value(),
            secret_key=settings.minio_secret_key.get_secret_value(),
            secure=settings.minio_secure,
            http_client=self._http,
        )
        self.max_size_bytes = settings.max_dataset_size_mb * 1024 * 1024

    def check_ready(self) -> bool:
        try:
            return self.client.bucket_exists(self.bucket)
        except Exception as error:
            logger.warning("MinIO readiness check failed (%s)", type(error).__name__)
            return False

    def download_file(self, bucket: str, object_key: str, destination: Path) -> Path:
        response = None
        try:
            info = self.client.stat_object(bucket, object_key)
            if info.size is not None and info.size > self.max_size_bytes:
                raise PermanentStorageError(
                    f"Input object exceeds configured size limit ({self.max_size_bytes} bytes)"
                )
            response = self.client.get_object(bucket, object_key)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("wb") as target:
                total_bytes = 0
                while chunk := response.read(1024 * 1024):
                    total_bytes += len(chunk)
                    if total_bytes > self.max_size_bytes:
                        raise PermanentStorageError(
                            "Input object exceeds configured size limit"
                        )
                    target.write(chunk)
        except S3Error as error:
            if error.code in {"NoSuchKey", "NoSuchBucket", "NotFound"}:
                raise ObjectNotFound(
                    f"Input object not found in bucket {bucket}"
                ) from error
            if error.code in {"AccessDenied", "InvalidAccessKeyId", "SignatureDoesNotMatch"}:
                raise PermanentStorageError(
                    f"MinIO rejected access to bucket {bucket}"
                ) from error
            raise StorageUnavailable(
                f"MinIO download failed ({error.code})"
            ) from error
        except PermanentStorageError:
            raise
        except Exception as error:
            raise StorageUnavailable(
                f"MinIO download failed ({type(error).__name__})"
            ) from error
        finally:
            if response is not None:
                response.close()
                response.release_conn()
        return destination

    def upload_file(
        self,
        source: Path,
        object_key: str,
        content_type: str = "text/csv",
    ) -> str:
        if not source.is_file():
            raise FileNotFoundError(f"Output file not found: {source}")
        try:
            self.client.fput_object(
                self.bucket,
                object_key,
                str(source),
                content_type=content_type,
            )
        except S3Error as error:
            if error.code in {"AccessDenied", "InvalidAccessKeyId", "SignatureDoesNotMatch", "NoSuchBucket"}:
                raise PermanentStorageError(
                    f"MinIO rejected upload to bucket {self.bucket}"
                ) from error
            raise StorageUnavailable(
                f"MinIO upload failed ({error.code})"
            ) from error
        except Exception as error:
            raise StorageUnavailable(
                f"MinIO upload failed ({type(error).__name__})"
            ) from error
        return object_key

    def read_json(self, object_key: str) -> dict | None:
        response = None
        try:
            response = self.client.get_object(self.bucket, object_key)
            payload = response.read(_MAX_METADATA_BYTES + 1)
            if len(payload) > _MAX_METADATA_BYTES:
                raise PermanentStorageError("Stored ETL metadata is too large")
            return json.loads(payload)
        except S3Error as error:
            if error.code in {"NoSuchKey", "NotFound"}:
                return None
            raise StorageUnavailable(
                f"MinIO metadata read failed ({error.code})"
            ) from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise PermanentStorageError("Stored ETL metadata is invalid") from error
        except PermanentStorageError:
            raise
        except Exception as error:
            if isinstance(error, StorageError):
                raise
            raise StorageUnavailable(
                f"MinIO metadata read failed ({type(error).__name__})"
            ) from error
        finally:
            if response is not None:
                response.close()
                response.release_conn()

    def write_json(self, object_key: str, value: dict) -> str:
        payload = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
        try:
            self.client.put_object(
                self.bucket,
                object_key,
                BytesIO(payload),
                length=len(payload),
                content_type="application/json",
            )
        except S3Error as error:
            if error.code in {"AccessDenied", "InvalidAccessKeyId", "SignatureDoesNotMatch", "NoSuchBucket"}:
                raise PermanentStorageError(
                    f"MinIO rejected metadata write to bucket {self.bucket}"
                ) from error
            raise StorageUnavailable(
                f"MinIO metadata write failed ({error.code})"
            ) from error
        except Exception as error:
            raise StorageUnavailable(
                f"MinIO metadata write failed ({type(error).__name__})"
            ) from error
        return object_key

    def close(self) -> None:
        self._http.clear()
