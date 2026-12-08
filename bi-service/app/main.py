import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.datasets import router as datasets_router
from app.api.routes.health import router as health_router
from app.analytics.engine import AnalyticsInputError
from app.core.config import Settings, get_settings
from app.services.datasets import (
    DatasetNotFoundError,
    DatasetService,
    DatasetStorageError,
    InvalidDatasetError,
)
from app.services.registry import DatasetRegistry
from app.storage.client import (
    DatasetTooLargeError,
    MinioStorageClient,
    ObjectStorage,
)

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    storage: ObjectStorage | None = None,
    dataset_service: DatasetService | None = None,
) -> FastAPI:
    """Create the API and wire its storage and dataset service dependencies."""
    resolved_settings = settings or get_settings()
    logging.basicConfig(
        level=resolved_settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if dataset_service is None:
        dataset_service = DatasetService(
            settings=resolved_settings,
            storage=storage or MinioStorageClient(resolved_settings),
            registry=DatasetRegistry(
                resolved_settings.dataset_registry_path
            ),
        )

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description="Dataset analytics for DataMind.",
    )
    app.state.dataset_service = dataset_service
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(health_router)
    app.include_router(datasets_router)

    @app.exception_handler(DatasetNotFoundError)
    async def dataset_not_found(
        _request: Request, error: DatasetNotFoundError
    ) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(InvalidDatasetError)
    async def invalid_dataset(
        _request: Request, error: InvalidDatasetError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(AnalyticsInputError)
    async def invalid_analytics_request(
        _request: Request, error: AnalyticsInputError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(DatasetTooLargeError)
    async def dataset_too_large(
        _request: Request, error: DatasetTooLargeError
    ) -> JSONResponse:
        return JSONResponse(status_code=413, content={"detail": str(error)})

    @app.exception_handler(DatasetStorageError)
    async def storage_unavailable(
        _request: Request, error: DatasetStorageError
    ) -> JSONResponse:
        logger.error("%s", error)
        return JSONResponse(
            status_code=502,
            content={"detail": "Unable to retrieve dataset from Silo."},
        )

    @app.exception_handler(Exception)
    async def unexpected_error(
        _request: Request, error: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled BI service error", exc_info=error)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal BI service error occurred."},
        )

    return app


app = create_app()
