import asyncio
import re
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, ValidationError

from app.integrations.ai_client import (
    AIAccessDenied,
    AIAuthenticationError,
    AIServiceUnavailable,
)
from app.storage.minio_client import (
    PermanentStorageError,
    StorageError,
    StorageUnavailable,
)

router = APIRouter(prefix="/api/v1/pipelines", tags=["Pipelines"])
bearer_scheme = HTTPBearer(auto_error=False)
_DATASET_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class PipelineExecutionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    dataset_id: str
    status: Literal["processing", "completed", "failed"]
    stage: Literal["download", "bronze", "silver", "gold", "bi_registered"] | None = None
    file_name: str | None = None
    event_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    failed_at: datetime | None = None
    prepared_rows: int | None = None
    prepared_columns: int | None = None
    quality: dict[str, Any] | None = None
    gold_profile: dict[str, Any] | None = None
    outputs: dict[str, str] | None = None
    kpis: dict[str, float | int] | None = None
    error: str | None = None


@router.get(
    "/{dataset_id}",
    response_model=PipelineExecutionResponse,
    response_model_exclude_none=True,
)
async def get_pipeline_execution(
    request: Request,
    dataset_id: str = Path(
        min_length=1,
        max_length=128,
        pattern=_DATASET_ID_PATTERN.pattern,
    ),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> PipelineExecutionResponse:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    ai_client = getattr(request.app.state, "ai_client", None)
    if ai_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dataset authorization is unavailable.",
        )
    try:
        await ai_client.authorize_dataset(
            dataset_id,
            request.headers.get("authorization", ""),
        )
    except AIAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except AIAccessDenied as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this dataset.",
        ) from error
    except AIServiceUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dataset authorization is unavailable.",
        ) from error

    storage = getattr(request.app.state, "storage", None)
    if storage is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Execution status storage is unavailable.",
        )

    object_key = f"etl/{dataset_id}/manifest.json"
    try:
        manifest = await asyncio.to_thread(storage.read_json, object_key)
    except StorageUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Execution status storage is temporarily unavailable.",
        ) from error
    except PermanentStorageError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The stored execution manifest is invalid.",
        ) from error
    except StorageError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Execution status storage is temporarily unavailable.",
        ) from error

    if manifest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No execution manifest was found for this dataset.",
        )

    try:
        execution = PipelineExecutionResponse.model_validate(manifest)
    except (TypeError, ValidationError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The stored execution manifest is invalid.",
        ) from error

    if execution.dataset_id != dataset_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The stored execution manifest is invalid.",
        )
    return execution
