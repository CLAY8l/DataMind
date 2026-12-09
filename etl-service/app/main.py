import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from app.config import Settings
from app.integrations.bi_client import BIClient
from app.logging_config import configure_logging
from app.messaging.consumer import DatasetPreparedConsumer
from app.pipeline import Pipeline
from app.storage.minio_client import MinioStorage

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    configure_logging(settings.log_level)
    settings.temp_dir.mkdir(parents=True, exist_ok=True)
    storage = MinioStorage(settings)
    bi_client = BIClient(settings)
    pipeline = Pipeline(settings, storage, bi_client)
    consumer = DatasetPreparedConsumer(settings, pipeline)
    app.state.settings = settings
    app.state.storage = storage
    app.state.bi_client = bi_client
    app.state.consumer = consumer
    consumer_task = asyncio.create_task(consumer.run(), name="dataset-prepared-consumer")
    try:
        yield
    finally:
        consumer_task.cancel()
        await asyncio.gather(consumer_task, return_exceptions=True)
        await bi_client.close()
        await asyncio.to_thread(storage.close)


app = FastAPI(title="DataMind ETL Service", version="1.0.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "etl-service"}


@app.get("/ready")
async def ready(request: Request) -> dict[str, str]:
    consumer = getattr(request.app.state, "consumer", None)
    storage = getattr(request.app.state, "storage", None)
    if consumer is None or storage is None:
        raise HTTPException(status_code=503, detail="ETL dependencies are starting")
    storage_ready = await asyncio.to_thread(storage.check_ready)
    if not consumer.is_ready or not storage_ready:
        raise HTTPException(status_code=503, detail="ETL dependencies are unavailable")
    return {"status": "ready", "service": "etl-service"}
