import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import aio_pika
import pytest

import app.messaging.publisher as publisher_module
from app.messaging.publisher import RabbitMQPublisher
from app.messaging.schemas import DatasetPreparedEvent, PreparedDatasetData, StorageInfo


def make_event():
    return DatasetPreparedEvent(
        data=PreparedDatasetData(
            dataset_id="dataset-1",
            storage=StorageInfo(
                bucket="datamind-datasets",
                object_key="prepared/dataset-1/prepared_dataset.csv",
            ),
            rows=1,
            columns=1,
        )
    )


def test_publisher_uses_confirms_persistent_delivery_and_mandatory_routing(
    monkeypatch,
):
    channel = SimpleNamespace(
        declare_exchange=AsyncMock(),
    )
    exchange = SimpleNamespace(publish=AsyncMock())
    channel.declare_exchange.return_value = exchange
    connection = SimpleNamespace(
        channel=AsyncMock(return_value=channel),
        close=AsyncMock(),
    )
    connect = AsyncMock(return_value=connection)
    monkeypatch.setattr(publisher_module.aio_pika, "connect_robust", connect)
    monkeypatch.setattr(
        publisher_module,
        "settings",
        SimpleNamespace(
            rabbitmq_url=SimpleNamespace(
                get_secret_value=lambda: "amqps://private-user:secret@broker/%2F"
            ),
            rabbitmq_connect_timeout_seconds=1,
            rabbitmq_publish_timeout_seconds=2,
            rabbitmq_close_timeout_seconds=1,
        ),
    )

    asyncio.run(RabbitMQPublisher().publish_dataset_prepared(make_event()))

    connect.assert_awaited_once_with(
        "amqps://private-user:secret@broker/%2F",
        timeout=1,
    )
    channel_config = connection.channel.await_args.kwargs
    assert channel_config == {
        "publisher_confirms": True,
        "on_return_raises": True,
    }
    exchange.publish.assert_awaited_once()
    message = exchange.publish.await_args.args[0]
    assert message.delivery_mode == aio_pika.DeliveryMode.PERSISTENT
    assert message.message_id
    assert exchange.publish.await_args.kwargs == {
        "routing_key": "dataset.prepared",
        "mandatory": True,
    }
    connection.close.assert_awaited_once()


def test_publisher_errors_are_propagated_without_logging_secrets(
    monkeypatch, caplog
):
    failure = RuntimeError("publish failed")
    exchange = SimpleNamespace(publish=AsyncMock(side_effect=failure))
    channel = SimpleNamespace(declare_exchange=AsyncMock(return_value=exchange))
    connection = SimpleNamespace(
        channel=AsyncMock(return_value=channel),
        close=AsyncMock(),
    )
    monkeypatch.setattr(
        publisher_module.aio_pika,
        "connect_robust",
        AsyncMock(return_value=connection),
    )
    monkeypatch.setattr(
        publisher_module,
        "settings",
        SimpleNamespace(
            rabbitmq_url=SimpleNamespace(
                get_secret_value=lambda: "amqps://private-user:secret@broker/%2F"
            ),
            rabbitmq_connect_timeout_seconds=1,
            rabbitmq_publish_timeout_seconds=2,
            rabbitmq_close_timeout_seconds=1,
        ),
    )

    with pytest.raises(RuntimeError, match="publish failed"):
        asyncio.run(RabbitMQPublisher().publish_dataset_prepared(make_event()))

    assert "secret" not in caplog.text
    assert "private-user" not in caplog.text
    connection.close.assert_awaited_once()
