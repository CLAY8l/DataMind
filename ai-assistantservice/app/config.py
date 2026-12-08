from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application settings
    app_name: str = "DataMind AI Assistant"
    app_version: str = "1.0.0"
    debug: bool = False
    cors_origins: str = "http://localhost:5173"
    database_url: str | None = None
    auth_service_base_url: str = "http://localhost:8001"
    auth_service_timeout: float = Field(default=5.0, gt=0)

    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"

    # Dataset settings
    max_upload_size_mb: int = 50
    data_dir: str = "data"

    # RabbitMQ
    rabbitmq_url: str

    # Silo / MinIO
    s3_endpoint: str = "localhost:9000"
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str = "datamind-datasets"
    s3_secure: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()