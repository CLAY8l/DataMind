import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.main import health, ready


def test_health_reports_process_state():
    assert asyncio.run(health()) == {
        "status": "healthy",
        "service": "etl-service",
    }


def test_readiness_requires_broker_and_object_storage():
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                consumer=SimpleNamespace(is_ready=True),
                storage=SimpleNamespace(check_ready=lambda: True),
            )
        )
    )
    assert asyncio.run(ready(request)) == {
        "status": "ready",
        "service": "etl-service",
    }

    request.app.state.consumer.is_ready = False
    with pytest.raises(HTTPException) as error:
        asyncio.run(ready(request))
    assert error.value.status_code == 503
