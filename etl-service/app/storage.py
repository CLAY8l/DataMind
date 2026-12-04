import os
import io
import pandas as pd
from minio import Minio
from minio.error import S3Error
from app.config import settings


class StorageClient:
    """
    MinIO storage client wrapper supporting robust downloading, uploading,
    and graceful local fallbacks or connection error handling during development.
    """

    def __init__(self):
        self.client = None
        self.bucket_name = settings.minio_bucket_name
        try:
            self.client = Minio(
                endpoint=settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure
            )
        except Exception as e:
            print(f"[Warning] Failed to initialize MinIO client: {e}")

    def ensure_bucket_exists(self):
        """Ensure the target bucket exists in MinIO, create if not."""
        if not self.client:
            return False
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
            return True
        except Exception as e:
            print(f"[Warning] Could not verify/create MinIO bucket: {e}")
            return False

    def download_csv_to_dataframe(self, object_name: str) -> pd.DataFrame:
        """
        Download a CSV file from MinIO bucket into a pandas DataFrame.
        """
        if not self.client:
            raise RuntimeError("MinIO client is not initialized.")
        
        try:
            response = self.client.get_object(self.bucket_name, object_name)
            csv_data = response.read()
            response.close()
            response.release_conn()
            return pd.read_csv(io.BytesIO(csv_data))
        except S3Error as e:
            raise FileNotFoundError(f"Object '{object_name}' not found in MinIO bucket '{self.bucket_name}': {e}")
        except Exception as e:
            raise RuntimeError(f"Error downloading from MinIO: {e}")

    def upload_dataframe_to_csv(self, df: pd.DataFrame, object_name: str) -> str:
        """
        Upload a pandas DataFrame as a CSV file to MinIO bucket.
        """
        if not self.client:
            raise RuntimeError("MinIO client is not initialized.")
        
        self.ensure_bucket_exists()
        csv_buffer = io.BytesIO()
        df.to_csv(csv_buffer, index=False)
        csv_bytes = csv_buffer.getvalue()
        
        try:
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=io.BytesIO(csv_bytes),
                length=len(csv_bytes),
                content_type="application/csv"
            )
            return f"minio://{self.bucket_name}/{object_name}"
        except Exception as e:
            raise RuntimeError(f"Error uploading to MinIO: {e}")
