from fastapi import Request

from app.services.datasets import DatasetService


def get_dataset_service(request: Request) -> DatasetService:
    return request.app.state.dataset_service
