
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.agents.dataset_agent import DatasetAgent
from app.orchestration.graph import build_graph
from app.config import settings
from app.tools.dataset_registry import DatasetRegistry
from app.tools.dataset_exporter import DatasetExporter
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

# Build the workflow and agent
graph = build_graph()
agent = DatasetAgent(graph)
registry = DatasetRegistry()
exporter = DatasetExporter()
storage_client = ObjectStorageClient()
rabbitmq_publisher = RabbitMQPublisher()


@router.post("/analyze")
async def analyze_dataset(
    file: UploadFile = File(...),
    dataset_description: str = Form(""),
    user_message: str = Form(
        "Analyze this dataset and recommend relevant KPIs."
    )
):
    # 1. Validate file extension
    allowed_extensions = {".csv", ".xlsx", ".xls", ".json"}

    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format."
        )

    # 2. Create a unique filename
    dataset_id = str(uuid4())

    upload_dir = Path(settings.data_dir) / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / f"{dataset_id}{extension}"

    try:
        # 3. Save uploaded file
        contents = await file.read()

        max_size = settings.max_upload_size_mb * 1024 * 1024

        if len(contents) > max_size:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the maximum upload size."
            )

        file_path.write_bytes(contents)

        # 4. Run the AI workflow
        result = agent.analyze_dataset(
            dataset_id=dataset_id,
            file_path=str(file_path),
            dataset_description=dataset_description,
            user_message=user_message
        )
        # Export the AI-selected columns
        prepared_file_path = (
            Path(settings.data_dir)
            / "processed"
            / dataset_id
            / "prepared_dataset.csv"
        )

        prepared_file_path = exporter.export_selected_columns(
            dataset=result["dataset"],
            selected_columns=result.get("selected_columns", []),
            output_path=str(prepared_file_path)
        )

        # 1. Upload the prepared CSV to Silo
        object_key = f"prepared/{dataset_id}/prepared_dataset.csv"

        storage_client.upload_file(
            file_path=prepared_file_path,
            object_key=object_key,
        )

        # 2. Build the dataset.prepared event
        event = DatasetPreparedEvent(
            data=PreparedDatasetData(
                dataset_id=dataset_id,
                storage=StorageInfo(
                    bucket=storage_client.bucket,
                    object_key=object_key,
                ),
                rows=len(result["dataset"]),
                columns=len([
                    column
                    for column in result.get("selected_columns", [])
                    if column.get("relevant") is True
                ]),
            )
        )

        # 3. Publish the event to RabbitMQ
        await rabbitmq_publisher.publish_dataset_prepared(event)

       # Remove the Pandas DataFrame from the LangGraph state
        serializable_result = {
            key: value
            for key, value in result.items()
            if key != "dataset"
        }

        registry.register(
            dataset_id=dataset_id,
            file_path=str(file_path),
            dataset_description=dataset_description,
            analysis_result=serializable_result
        )
        # 5. Return analysis results
        return {
            "dataset_id": dataset_id,
            "dataset_profile": result.get("dataset_profile"),
            "dataset_understanding": result.get("dataset_understanding"),
            "selected_columns": result.get("selected_columns"),
            "excluded_columns": result.get("excluded_columns"),
            "identified_kpis": result.get("identified_kpis"),
            "recommended_kpis": result.get("recommended_kpis"),
            "kpi_results": result.get("kpi_results"),
            "prepared_dataset_path": prepared_file_path,
            "prepared_dataset_rows": len(result["dataset"]),
            "prepared_dataset_columns": [
                column["name"]
                for column in result.get("selected_columns", [])
                if column.get("relevant") is True],
            "storage": {
                "provider": "minio",
                "bucket": storage_client.bucket,
                "object_key": object_key,
            },
            "event_id": str(event.event_id),
            
            }
    

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Dataset analysis failed: {str(error)}"
        ) from error

    finally:
        await file.close()


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str):

    dataset_info = registry.get(dataset_id)

    if dataset_info is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    return dataset_info
