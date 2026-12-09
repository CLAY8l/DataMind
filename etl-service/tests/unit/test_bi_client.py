import asyncio
from unittest.mock import AsyncMock

import httpx

from app.integrations.bi_client import BIClient


def test_registration_uses_existing_bi_request_schema(etl_settings):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(201, json={"dataset_id": "dataset-1"})

    client = BIClient(
        etl_settings,
        httpx.AsyncClient(
            base_url="http://bi.test",
            transport=httpx.MockTransport(handler),
        ),
    )

    async def register_and_close():
        try:
            return await client.register_dataset(
                "dataset-1",
                "datamind-datasets",
                "gold/dataset-1/processed_dataset.csv",
                {"event_id": "event-1"},
            )
        finally:
            await client.close()

    result = asyncio.run(register_and_close())
    body = requests[0].read().decode()
    assert requests[0].url.path == "/api/v1/datasets/register"
    assert '"dataset_id":"dataset-1"' in body
    assert '"bucket":"datamind-datasets"' in body
    assert '"object_key":"gold/dataset-1/processed_dataset.csv"' in body
    assert '"event_id":"event-1"' in body
    assert result == {"dataset_id": "dataset-1"}


def test_transient_bi_failure_is_retried(etl_settings, monkeypatch):
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(201, json={"dataset_id": "dataset-1"})

    settings = etl_settings.model_copy(update={"bi_max_retries": 2})
    client = BIClient(
        settings,
        httpx.AsyncClient(
            base_url="http://bi.test",
            transport=httpx.MockTransport(handler),
        ),
    )
    monkeypatch.setattr("app.integrations.bi_client.asyncio.sleep", AsyncMock())

    async def register_and_close():
        try:
            return await client.register_dataset(
                "dataset-1", "datamind-datasets", "gold/key.csv", {}
            )
        finally:
            await client.close()

    assert asyncio.run(register_and_close()) == {"dataset_id": "dataset-1"}
    assert calls == 2
