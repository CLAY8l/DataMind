from collections.abc import Mapping

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import Dataset


_CREATE_FIELDS = {
    "id",
    "name",
    "original_filename",
    "file_format",
    "file_size",
    "row_count",
    "column_count",
    "description",
    "storage_provider",
    "storage_bucket",
    "original_object_key",
    "prepared_object_key",
    "processed_object_key",
    "upload_status",
    "analysis_status",
    "analysis_result",
}
_UPDATE_FIELDS = _CREATE_FIELDS - {"id"}


class DatasetRepository:
    """Dataset metadata operations; transaction commit and rollback belong to callers."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, owner_id: str, values: Mapping[str, object]) -> Dataset:
        supplied_fields = set(values)
        if "user_id" in supplied_fields:
            raise ValueError("Dataset ownership must come from the authenticated user.")
        unsupported_fields = supplied_fields - _CREATE_FIELDS
        if unsupported_fields:
            raise ValueError(
                f"Unsupported dataset fields: {', '.join(sorted(unsupported_fields))}"
            )

        dataset = Dataset(user_id=owner_id, **dict(values))
        self._session.add(dataset)
        self._session.flush()
        return dataset

    def get_owned(self, dataset_id: str, owner_id: str) -> Dataset | None:
        statement = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.user_id == owner_id,
        )
        return self._session.scalar(statement)

    def update_owned(
        self,
        dataset_id: str,
        owner_id: str,
        values: Mapping[str, object],
    ) -> Dataset | None:
        unsupported_fields = set(values) - _UPDATE_FIELDS
        if unsupported_fields:
            raise ValueError(
                f"Unsupported dataset fields: {', '.join(sorted(unsupported_fields))}"
            )

        if not values:
            return self.get_owned(dataset_id, owner_id)

        statement = (
            update(Dataset)
            .where(
                Dataset.id == dataset_id,
                Dataset.user_id == owner_id,
            )
            .values(**dict(values))
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        if result.rowcount != 1:
            return None
        return self.get_owned(dataset_id, owner_id)

    def delete_owned(self, dataset_id: str, owner_id: str) -> bool:
        statement = (
            delete(Dataset)
            .where(
                Dataset.id == dataset_id,
                Dataset.user_id == owner_id,
            )
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        return result.rowcount == 1
