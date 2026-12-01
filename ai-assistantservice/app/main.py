
from fastapi import FastAPI

from app.api.routes.datasets import router as datasets_router
from app.config import settings


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered dataset analysis and KPI recommendation service."
)

# Register API routes
app.include_router(
    datasets_router,
    prefix="/api/v1"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to DataMind AI Assistant Service",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name
    }
