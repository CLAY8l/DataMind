
from pathlib import Path

from minio import Minio

from app.config import settings


class ObjectStorageClient:

    def __init__(self):
        self.bucket = settings.s3_bucket

        self.client = Minio(
            endpoint=settings.s3_endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            secure=settings.s3_secure,
        )

    def ensure_bucket(self):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def upload_file(self, file_path: str, object_key: str) -> str:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        self.ensure_bucket()

        self.client.fput_object(
            bucket_name=self.bucket,
            object_name=object_key,
            file_path=str(path),
            content_type="text/csv",
        )

        return object_key
