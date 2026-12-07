import logging
from datetime import datetime, timezone
from io import BytesIO
from typing import Any

import pandas as pd

from app.analytics.engine import AnalyticsEngine
from app.core.config import Settings
from app.schemas.analytics import AggregateRequest, KPIRequest, TrendRequest
from app.schemas.datasets import DatasetRegistrationRequest
from app.services.registry import DatasetRegistry
from app.storage.client import (
    DatasetTooLargeError,
    ObjectStorage,
    StorageObjectNotFound,
    StorageError,
)

logger = logging.getLogger(__name__)


class DatasetNotFoundError(Exception):
    """Raised when a dataset is not registered or its Silo object is missing."""


class DatasetStorageError(Exception):
    """Raised when the BI service cannot access Silo."""


class InvalidDatasetError(Exception):
    """Raised when a downloaded object is not a readable CSV dataset."""


class DatasetService:
    """Coordinate Silo downloads, dataset registration, and analytics."""

    def __init__(
        self,
        settings: Settings,
        storage: ObjectStorage,
        registry: DatasetRegistry,
        analytics: AnalyticsEngine | None = None,
    ):
        self.settings = settings
        self.storage = storage
        self.registry = registry
        self.analytics = analytics or AnalyticsEngine()

    def register(
        self, request: DatasetRegistrationRequest
    ) -> dict[str, Any]:
        bucket = request.storage.bucket or self.settings.s3_bucket
        object_key = request.storage.object_key or (
            self.settings.processed_object_key_template.format(
                dataset_id=request.dataset_id
            )
        )
        dataframe = self._download_dataframe(
            request.dataset_id,
            bucket,
            object_key,
        )
        registered_at = datetime.now(timezone.utc).isoformat()
        record = {
            "dataset_id": request.dataset_id,
            "storage": {
                "provider": "minio",
                "bucket": bucket,
                "object_key": object_key,
            },
            "file_format": "csv",
            "registered_at": registered_at,
            "metadata": request.metadata,
        }
        self.registry.put(request.dataset_id, record)
        logger.info(
            "Registered dataset %s from bucket %s",
            request.dataset_id,
            bucket,
        )
        return {
            "dataset_id": request.dataset_id,
            "bucket": bucket,
            "object_key": object_key,
            "rows": int(len(dataframe)),
            "columns": int(len(dataframe.columns)),
        }

    def overview(self, dataset_id: str) -> dict[str, Any]:
        dataframe, record = self._load_registered(dataset_id)
        return {
            "dataset_id": dataset_id,
            **self.analytics.overview(dataframe),
            "metadata": record,
        }

    def calculate_kpis(
        self, dataset_id: str, request: KPIRequest
    ) -> dict[str, Any]:
        dataframe, _ = self._load_registered(dataset_id)
        return {
            "dataset_id": dataset_id,
            "results": self.analytics.calculate_kpis(
                dataframe, request.definitions
            ),
        }

    def aggregate(
        self, dataset_id: str, request: AggregateRequest
    ) -> dict[str, Any]:
        dataframe, _ = self._load_registered(dataset_id)
        return {
            "dataset_id": dataset_id,
            **self.analytics.aggregate(dataframe, request),
        }

    def trends(
        self, dataset_id: str, request: TrendRequest
    ) -> dict[str, Any]:
        dataframe, _ = self._load_registered(dataset_id)
        return {
            "dataset_id": dataset_id,
            **self.analytics.trends(dataframe, request),
        }

    def report(self, dataset_id: str) -> dict[str, Any]:
        dataframe, record = self._load_registered(dataset_id)
        return {
            "dataset_id": dataset_id,
            "metadata": record,
            **self.analytics.report(dataframe),
        }

    def _load_registered(
        self, dataset_id: str
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        record = self.registry.get(dataset_id)
        if record is None:
            raise DatasetNotFoundError(
                f"Dataset '{dataset_id}' has not been registered."
            )
        storage = record["storage"]
        dataframe = self._download_dataframe(
            dataset_id,
            storage["bucket"],
            storage["object_key"],
        )
        return dataframe, record

    def _download_dataframe(
        self, dataset_id: str, bucket: str, object_key: str
    ) -> pd.DataFrame:
        max_bytes = self.settings.max_dataset_size_mb * 1024 * 1024
        try:
            content = self.storage.download_bytes(bucket, object_key, max_bytes)
        except StorageObjectNotFound as error:
            raise DatasetNotFoundError(
                f"Dataset '{dataset_id}' was not found in Silo."
            ) from error
        except StorageError as error:
            raise DatasetStorageError(
                f"Unable to retrieve dataset '{dataset_id}' from Silo."
            ) from error

        try:
            dataframe = pd.read_csv(BytesIO(content))
        except (
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
            UnicodeDecodeError,
        ) as error:
            raise InvalidDatasetError(
                f"Dataset '{dataset_id}' is not a readable CSV file."
            ) from error
        return dataframe
