import asyncio

import aio_pika
import pytest

from app.messaging.consumer import DatasetPreparedConsumer


class FakeQueue:
    def __init__(self, name, declarations, started=None):
        self.name = name
        self.declarations = declarations
        self.started = started
        self.bindings = []

    async def bind(self, exchange, routing_key):
        self.bindings.append((exchange.name, routing_key))

    async def consume(self, callback, no_ack):
        assert no_ack is False
        self.declarations["consumer"] = (self.name, callback)
        self.started.set()


class FakeChannel:
    def __init__(self, started):
        self.declarations = {"exchanges": {}, "queues": {}}
        self.queues = {}
        self.started = started
        self.default_exchange = object()

    async def set_qos(self, prefetch_count):
        self.declarations["prefetch"] = prefetch_count

    async def declare_exchange(self, name, exchange_type, durable):
        self.declarations["exchanges"][name] = (exchange_type, durable)
        return type("Exchange", (), {"name": name})()

    async def declare_queue(self, name, durable, arguments=None):
        self.declarations["queues"][name] = {
            "durable": durable,
            "arguments": arguments,
        }
        queue = FakeQueue(name, self.declarations, self.started)
        self.queues[name] = queue
        return queue


class FakeConnection:
    def __init__(self, channel):
        self._channel = channel
        self.connected = asyncio.Event()
        self.connected.set()
        self.is_closed = False

    async def channel(self, publisher_confirms):
        assert publisher_confirms
        return self._channel

    async def close(self):
        self.is_closed = True


def test_consumer_declares_exchange_queue_retry_and_dead_letter(monkeypatch, etl_settings):
    async def run():
        started = asyncio.Event()
        channel = FakeChannel(started)
        connection = FakeConnection(channel)

        async def connect(*args, **kwargs):
            return connection

        monkeypatch.setattr(aio_pika, "connect_robust", connect)
        service = DatasetPreparedConsumer(etl_settings, object())
        task = asyncio.create_task(service.run())
        await asyncio.wait_for(started.wait(), timeout=1)
        try:
            assert channel.declarations["exchanges"]["datamind.events"] == (
                aio_pika.ExchangeType.TOPIC,
                True,
            )
            main_queue = channel.declarations["queues"]["datamind.etl.dataset-prepared"]
            assert main_queue["durable"]
            assert main_queue["arguments"]["x-dead-letter-exchange"] == "datamind.etl.dead"
            assert channel.queues["datamind.etl.dataset-prepared"].bindings == [
                ("datamind.events", "dataset.prepared")
            ]
            assert channel.queues["datamind.etl.dataset-prepared.dlq"].bindings == [
                ("datamind.etl.dead", "dataset.prepared.failed")
            ]
            retry_queue = channel.declarations["queues"][
                "datamind.etl.dataset-prepared.retry"
            ]
            assert retry_queue["arguments"]["x-message-ttl"] == 30_000
            assert retry_queue["arguments"]["x-dead-letter-exchange"] == "datamind.events"
        finally:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

    asyncio.run(run())
