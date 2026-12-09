import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.messaging.consumer import DatasetPreparedConsumer
from app.pipeline import PermanentProcessingError, TransientProcessingError


def make_message():
    return SimpleNamespace(
        body=b"""{
          "event_id":"d40745f6-f8be-4d78-9690-c7e67cc985a3",
          "event_type":"dataset.prepared","event_version":"1.0",
          "occurred_at":"2026-12-09T12:00:00Z",
          "source":"ai-assistant-service",
          "data":{"dataset_id":"dataset-1","file_name":"input.csv",
          "file_format":"csv","storage":{"provider":"minio",
          "bucket":"datamind-datasets","object_key":"prepared/input.csv"},
          "rows":1,"columns":1}
        }""",
        headers={},
        content_type="application/json",
        message_id="event-1",
        type="dataset.prepared",
        ack=AsyncMock(),
        reject=AsyncMock(),
        nack=AsyncMock(),
    )


def consumer(settings, pipeline):
    result = DatasetPreparedConsumer(settings, pipeline)
    result._channel = SimpleNamespace(
        default_exchange=SimpleNamespace(publish=AsyncMock())
    )
    return result


def test_message_acknowledged_only_after_pipeline_success(etl_settings):
    pipeline = SimpleNamespace(process=AsyncMock(return_value={}))
    message = make_message()
    asyncio.run(consumer(etl_settings, pipeline)._on_message(message))
    pipeline.process.assert_awaited_once()
    message.ack.assert_awaited_once()
    message.reject.assert_not_awaited()


def test_permanent_failure_is_dead_lettered(etl_settings):
    pipeline = SimpleNamespace(
        process=AsyncMock(side_effect=PermanentProcessingError("invalid input"))
    )
    message = make_message()
    asyncio.run(consumer(etl_settings, pipeline)._on_message(message))
    message.reject.assert_awaited_once_with(requeue=False)
    message.ack.assert_not_awaited()


def test_transient_failure_is_retried_before_original_ack(etl_settings):
    pipeline = SimpleNamespace(
        process=AsyncMock(side_effect=TransientProcessingError("offline"))
    )
    service = consumer(etl_settings, pipeline)
    message = make_message()
    asyncio.run(service._on_message(message))
    service._channel.default_exchange.publish.assert_awaited_once()
    message.ack.assert_awaited_once()
    message.reject.assert_not_awaited()


def test_retry_limit_routes_to_dead_letter(etl_settings):
    pipeline = SimpleNamespace(
        process=AsyncMock(side_effect=TransientProcessingError("offline"))
    )
    service = consumer(etl_settings, pipeline)
    message = make_message()
    message.headers = {"etl-retry-count": etl_settings.rabbitmq_max_retries}
    asyncio.run(service._on_message(message))
    message.reject.assert_awaited_once_with(requeue=False)
    message.ack.assert_not_awaited()
