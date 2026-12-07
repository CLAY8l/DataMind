from typing import Any

from fastapi import APIRouter, Depends

from app.api.dependencies import get_dataset_service
from app.schemas.analytics import AggregateRequest, KPIRequest, TrendRequest
from app.schemas.datasets import (
    DatasetLoadResponse,
    DatasetRegistrationRequest,
)
from app.services.datasets import DatasetService

router = APIRouter(prefix="/api/v1/datasets", tags=["Datasets"])


@router.post(
    "/register",
    response_model=DatasetLoadResponse,
    status_code=201,
)
def register_dataset(
    request: DatasetRegistrationRequest,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.register(request)


@router.get("/{dataset_id}/overview")
def get_dataset_overview(
    dataset_id: str,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.overview(dataset_id)


@router.post("/{dataset_id}/kpis")
def calculate_kpis(
    dataset_id: str,
    request: KPIRequest,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.calculate_kpis(dataset_id, request)


@router.post("/{dataset_id}/aggregate")
def aggregate_dataset(
    dataset_id: str,
    request: AggregateRequest,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.aggregate(dataset_id, request)


@router.post("/{dataset_id}/trends")
def analyze_trends(
    dataset_id: str,
    request: TrendRequest,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.trends(dataset_id, request)


@router.get("/{dataset_id}/report")
def get_analytical_report(
    dataset_id: str,
    service: DatasetService = Depends(get_dataset_service),
) -> dict[str, Any]:
    return service.report(dataset_id)
