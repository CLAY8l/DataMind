
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from sqlalchemy.orm import Session

from app.agents.dataset_agent import DatasetAgent
from app.orchestration.graph import build_graph
from app.config import settings
from app.api.dependencies.auth import get_current_user_id
from app.database import get_db
from app.repositories.dataset_repository import DatasetRepository
from app.tools.dataset_exporter import DatasetExporter
from app.tools.dataset_loader import DatasetLoader
from app.storage.object_storage import ObjectStorageClient
from app.messaging.publisher import RabbitMQPublisher
from app.messaging.schemas import (
    DatasetPreparedEvent,
    PreparedDatasetData,
    StorageInfo,
)

router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)
logger = logging.getLogger(__name__)

# Build the workflow and agent
graph = build_graph()
agent = DatasetAgent(graph)
exporter = DatasetExporter()
storage_client = ObjectStorageClient()
rabbitmq_publisher = RabbitMQPublisher()


def _record_failed_dataset(
    db: Session,
    dataset_id: str,
    owner_id: str,
) -> None:
    try:
        dataset = DatasetRepository(db).update_owned(
            dataset_id,
            owner_id,
            {
                "upload_status": "failed",
                "analysis_status": "failed",
            },
        )
        if dataset is None:
            raise RuntimeError("Dataset failure status could not be recorded.")
        db.commit()
    except Exception:
        db.rollback()
        raise


async def _write_upload_stream(
    file: UploadFile,
    destination: Path,
    max_size_bytes: int,
) -> int:
    size = 0
    with destination.open("xb") as output:
        while chunk := await file.read(64 * 1024):
            size += len(chunk)
            if size > max_size_bytes:
                raise HTTPException(
                    status_code=413,
                    detail="File exceeds the maximum upload size.",
                )
            output.write(chunk)

    if size == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    return size


def _cleanup_uploaded_objects(
    dataset_id: str,
    object_keys: list[str],
) -> None:
    allowed_keys = {
        f"original/{dataset_id}/original.{extension}"
        for extension in ("csv", "xlsx", "xls", "json")
    }
    allowed_keys.add(
        f"prepared/{dataset_id}/prepared_dataset.csv"
    )
    for object_key in reversed(object_keys):
        if object_key not in allowed_keys:
            logger.error(
                "Skipping cleanup for unexpected object key on dataset %s",
                dataset_id,
            )
            continue
        try:
            storage_client.delete_object(object_key)
        except Exception as error:
            logger.error(
                "Object cleanup failed for dataset %s (%s)",
                dataset_id,
                type(error).__name__,
            )


@router.post("/analyze")
async def analyze_dataset(
    file: UploadFile = File(...),
    dataset_description: str = Form(""),
    user_message: str = Form(
        "Analyze this dataset and recommend relevant KPIs."
    ),
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    temporary_directory: TemporaryDirectory[str] | None = None
    dataset_object_keys: list[str] = []
    event_publication_started = False
    try:
        allowed_extensions = {".csv", ".xlsx", ".xls", ".json"}

        original_filename = Path(
            (file.filename or "").replace("\\", "/")
        ).name
        extension = Path(original_filename).suffix.lower()

        if extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file format."
            )

        dataset_id = str(uuid4())
        original_object_key = (
            f"original/{dataset_id}/original{extension}"
        )
        prepared_object_key = (
            f"prepared/{dataset_id}/prepared_dataset.csv"
        )

        data_dir = Path(settings.data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        temporary_directory = TemporaryDirectory(
            prefix="datamind-upload-",
            dir=data_dir,
        )
        temporary_path = Path(temporary_directory.name)
        file_path = temporary_path / f"original{extension}"
        prepared_file_path = temporary_path / "prepared_dataset.csv"
        max_size = settings.max_upload_size_mb * 1024 * 1024

        file_size = await _write_upload_stream(file, file_path, max_size)
        try:
            validated_dataset = DatasetLoader().load(str(file_path))
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Uploaded file is malformed or its content does not "
                    "match the file extension."
                ),
            ) from error

        initial_values = {
            "id": dataset_id,
            "name": Path(original_filename).stem,
            "original_filename": original_filename,
            "file_format": extension.lstrip("."),
            "file_size": file_size,
            "description": dataset_description,
            "storage_provider": "minio",
            "storage_bucket": storage_client.bucket,
            "original_object_key": original_object_key,
            "prepared_object_key": prepared_object_key,
            "upload_status": "pending",
            "analysis_status": "processing",
        }
        try:
            DatasetRepository(db).create(owner_id, initial_values)
            db.commit()
        except Exception as error:
            db.rollback()
            logger.error(
                "Unable to create dataset record %s (%s)",
                dataset_id,
                type(error).__name__,
            )
            raise HTTPException(
                status_code=500,
                detail="Dataset analysis failed."
            ) from error

        try:
            result = agent.analyze_dataset(
                dataset_id=dataset_id,
                file_path=str(file_path),
                dataset_description=dataset_description,
                user_message=user_message,
                dataset=validated_dataset,
            )

            prepared_file_path = exporter.export_selected_columns(
                dataset=result["dataset"],
                selected_columns=result.get("selected_columns", []),
                output_path=str(prepared_file_path)
            )

            original_content_type = {
                ".csv": "text/csv",
                ".xlsx": (
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
                ".xls": "application/vnd.ms-excel",
                ".json": "application/json",
            }[extension]
            dataset_object_keys.append(original_object_key)
            storage_client.upload_file(
                file_path=str(file_path),
                object_key=original_object_key,
                content_type=original_content_type,
            )
            dataset_object_keys.append(prepared_object_key)
            storage_client.upload_file(
                file_path=prepared_file_path,
                object_key=prepared_object_key,
            )

            event = DatasetPreparedEvent(
                data=PreparedDatasetData(
                    dataset_id=dataset_id,
                    storage=StorageInfo(
                        bucket=storage_client.bucket,
                        object_key=prepared_object_key,
                    ),
                    rows=len(result["dataset"]),
                    columns=len([
                        column
                        for column in result.get("selected_columns", [])
                        if column.get("relevant") is True
                    ]),
                )
            )

            event_publication_started = True
            await rabbitmq_publisher.publish_dataset_prepared(event)

            serializable_result = {
                key: value
                for key, value in result.items()
                if key != "dataset"
            }

            relevant_columns = [
                column
                for column in result.get("selected_columns", [])
                if column.get("relevant") is True
            ]
            dataset = DatasetRepository(db).update_owned(
                dataset_id,
                owner_id,
                {
                    "row_count": len(result["dataset"]),
                    "column_count": len(relevant_columns),
                    "analysis_result": serializable_result,
                    "upload_status": "completed",
                    "analysis_status": "completed",
                },
            )
            if dataset is None:
                raise RuntimeError("Dataset record could not be updated.")
            db.commit()

            return {
                "dataset_id": dataset_id,
                "dataset_profile": result.get("dataset_profile"),
                "dataset_understanding": result.get("dataset_understanding"),
                "selected_columns": result.get("selected_columns"),
                "excluded_columns": result.get("excluded_columns"),
                "identified_kpis": result.get("identified_kpis"),
                "recommended_kpis": result.get("recommended_kpis"),
                "kpi_results": result.get("kpi_results"),
                "prepared_dataset_rows": len(result["dataset"]),
                "prepared_dataset_columns": [
                    column["name"] for column in relevant_columns
                ],
                "storage": {
                    "provider": "minio",
                    "bucket": storage_client.bucket,
                    "object_key": prepared_object_key,
                },
                "event_id": str(event.event_id),
            }

        except Exception as error:
            db.rollback()
            if not event_publication_started:
                _cleanup_uploaded_objects(
                    dataset_id,
                    dataset_object_keys,
                )
            try:
                _record_failed_dataset(db, dataset_id, owner_id)
            except Exception as status_error:
                logger.error(
                    "Dataset processing failed for %s (%s); failure status "
                    "could not be recorded (%s)",
                    dataset_id,
                    type(error).__name__,
                    type(status_error).__name__,
                )
                raise HTTPException(
                    status_code=500,
                    detail="Dataset analysis failed.",
                ) from status_error

            if isinstance(error, HTTPException):
                raise

            logger.error(
                "Dataset processing failed for %s (%s)",
                dataset_id,
                type(error).__name__,
            )
            raise HTTPException(
                status_code=500,
                detail="Dataset analysis failed."
            ) from error
    except HTTPException:
        raise
    except Exception as error:
        logger.error(
            "Dataset request failed (%s)",
            type(error).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="Dataset analysis failed."
        ) from error
    finally:
        if temporary_directory is not None:
            try:
                temporary_directory.cleanup()
            except OSError as error:
                logger.error(
                    "Temporary upload cleanup failed (%s)",
                    type(error).__name__,
                )
        await file.close()


@router.get("/{dataset_id}")
def get_dataset(
    dataset_id: str,
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    dataset_info = DatasetRepository(db).get_owned(dataset_id, owner_id)

    if (
        dataset_info is None
        or dataset_info.analysis_status != "completed"
        or dataset_info.analysis_result is None
    ):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    return {
        "dataset_id": dataset_info.id,
        "dataset_description": dataset_info.description or "",
        "analysis_result": dataset_info.analysis_result,
    }
