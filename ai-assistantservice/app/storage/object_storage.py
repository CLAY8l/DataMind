
from pathlib import Path

from minio import Minio
from minio.error import S3Error
from urllib3 import PoolManager, Timeout
from urllib3.util.retry import Retry

from app.config import settings


class ObjectStorageClient:

    def __init__(self):
        self.bucket = settings.s3_bucket
        self._http_client = PoolManager(
            timeout=Timeout(
                connect=settings.s3_connect_timeout_seconds,
                read=settings.s3_read_timeout_seconds,
            ),
            retries=Retry(total=0),
        )

        self.client = Minio(
            endpoint=settings.s3_endpoint,
            access_key=settings.s3_access_key.get_secret_value(),
            secret_key=settings.s3_secret_key.get_secret_value(),
            secure=settings.s3_secure,
            http_client=self._http_client,
        )

    def upload_file(
        self,
        file_path: str,
        object_key: str,
        content_type: str = "text/csv",
    ) -> str:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        try:
            self.client.fput_object(
                bucket_name=self.bucket,
                object_name=object_key,
                file_path=str(path),
                content_type=content_type,
            )
        except S3Error as error:
            if error.code == "NoSuchBucket":
                raise RuntimeError(
                    "The configured Silo bucket has not been provisioned."
                ) from error
            raise

        return object_key

    def delete_object(self, object_key: str) -> None:
        self.client.remove_object(
            bucket_name=self.bucket,
            object_name=object_key,
        )

    def close(self) -> None:
        self._http_client.clear()
