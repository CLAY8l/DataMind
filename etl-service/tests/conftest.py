import pytest
from pydantic import SecretStr

from app.config import Settings


@pytest.fixture
def etl_settings(tmp_path):
    return Settings(
        rabbitmq_url=SecretStr("amqp://etl:password@localhost:5672/%2F"),
        minio_access_key=SecretStr("etl-access"),
        minio_secret_key=SecretStr("etl-secret-value"),
        temp_dir=tmp_path / "work",
        bi_max_retries=1,
        rabbitmq_max_retries=2,
    )
