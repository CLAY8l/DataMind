import os
import pandas as pd
from app.config import settings
from app.storage import StorageClient


class ETLLoader:
    """
    Handles saving processed ETL output data based on ETL_LOAD_MODE configuration:
    - 'local': save to local directory (e.g. data/processed/)
    - 'minio': upload to MinIO storage bucket (silver layer)
    - 'both': save locally and upload to MinIO
    """

    def __init__(self):
        self.storage_client = StorageClient()

    def save(self, df: pd.DataFrame, file_name: str) -> dict:
        mode = settings.etl_load_mode.lower()
        results = {}

        if mode in ["local", "both"]:
            output_dir = settings.etl_local_output_dir
            os.makedirs(output_dir, exist_ok=True)
            local_path = os.path.join(output_dir, file_name)
            df.to_csv(local_path, index=False)
            results["local_path"] = local_path

        if mode in ["minio", "both"]:
            object_name = f"{settings.etl_minio_output_prefix.strip('/')}/{file_name}"
            try:
                minio_uri = self.storage_client.upload_dataframe_to_csv(df, object_name)
                results["minio_uri"] = minio_uri
            except Exception as e:
                results["minio_error"] = str(e)

        return results
