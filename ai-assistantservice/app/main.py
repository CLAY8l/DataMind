
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.datasets import router as datasets_router
from app.config import settings
from app.api.routes.conversations import router as conversations_router

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered dataset analysis and KPI recommendation service."
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.cors_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

# Register API routes
app.include_router(
    datasets_router,
    prefix="/api/v1"
)
app.include_router(
    conversations_router,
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
