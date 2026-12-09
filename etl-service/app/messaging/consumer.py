import asyncio
import logging

import aio_pika
from aio_pika import DeliveryMode, Message
from pydantic import ValidationError

from app.config import Settings
from app.messaging.schemas import DatasetPreparedEvent
from app.pipeline import (
    PermanentProcessingError,
    Pipeline,
)

logger = logging.getLogger(__name__)


class DatasetPreparedConsumer:
    def __init__(self, settings: Settings, pipeline: Pipeline):
        self.settings = settings
        self.pipeline = pipeline
        self._connection = None
        self._channel = None
        self._ready = False

    @property
    def is_ready(self) -> bool:
        return bool(
            self._ready
            and self._connection is not None
            and self._connection.connected.is_set()
            and not self._connection.is_closed
        )

    async def run(self) -> None:
        delay = 1
        while True:
            try:
                self._connection = await aio_pika.connect_robust(
                    self.settings.rabbitmq_url.get_secret_value(),
                    timeout=self.settings.rabbitmq_connect_timeout_seconds,
                )
                self._channel = await self._connection.channel(
                    publisher_confirms=True
                )
                await self._channel.set_qos(
                    prefetch_count=self.settings.rabbitmq_prefetch
                )
                exchange = await self._channel.declare_exchange(
                    self.settings.rabbitmq_exchange,
                    aio_pika.ExchangeType.TOPIC,
                    durable=True,
                )
                dead_exchange = await self._channel.declare_exchange(
                    self.settings.rabbitmq_dead_letter_exchange,
                    aio_pika.ExchangeType.TOPIC,
                    durable=True,
                )
                dead_queue = await self._channel.declare_queue(
                    self.settings.rabbitmq_dead_letter_queue,
                    durable=True,
                )
                await dead_queue.bind(
                    dead_exchange, routing_key="dataset.prepared.failed"
                )
                queue = await self._channel.declare_queue(
                    self.settings.rabbitmq_queue,
                    durable=True,
                    arguments={
                        "x-dead-letter-exchange":
                            self.settings.rabbitmq_dead_letter_exchange,
                        "x-dead-letter-routing-key": "dataset.prepared.failed",
                    },
                )
                await queue.bind(
                    exchange, routing_key=self.settings.rabbitmq_routing_key
                )
                await self._channel.declare_queue(
                    self.settings.rabbitmq_retry_queue,
                    durable=True,
                    arguments={
                        "x-message-ttl": self.settings.rabbitmq_retry_delay_ms,
                        "x-dead-letter-exchange": self.settings.rabbitmq_exchange,
                        "x-dead-letter-routing-key":
                            self.settings.rabbitmq_routing_key,
                    },
                )
                await queue.consume(self._on_message, no_ack=False)
                self._ready = True
                logger.info(
                    "RabbitMQ consumer ready on queue %s",
                    self.settings.rabbitmq_queue,
                )
                await asyncio.Future()
            except asyncio.CancelledError:
                raise
            except Exception as error:
                self._ready = False
                logger.error(
                    "RabbitMQ consumer connection failed (%s)",
                    type(error).__name__,
                )
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30)
            finally:
                self._ready = False
                if self._connection is not None and not self._connection.is_closed:
                    try:
                        await self._connection.close()
                    except Exception:
                        logger.exception("RabbitMQ connection close failed")
                self._connection = None
                self._channel = None

    async def _on_message(self, message: aio_pika.IncomingMessage) -> None:
        try:
            event = DatasetPreparedEvent.model_validate_json(message.body)
        except ValidationError:
            logger.error("Rejecting invalid dataset.prepared event")
            await message.reject(requeue=False)
            return

        headers = dict(message.headers or {})
        try:
            retry_count = int(headers.get("etl-retry-count", 0))
        except (TypeError, ValueError):
            retry_count = self.settings.rabbitmq_max_retries

        try:
            await self.pipeline.process(event)
        except PermanentProcessingError as error:
            logger.error(
                "Permanently rejected dataset %s (%s)",
                event.data.dataset_id,
                type(error).__name__,
            )
            await message.reject(requeue=False)
            return
        except Exception as error:
            logger.warning(
                "Transient processing failure for dataset %s (%s)",
                event.data.dataset_id,
                type(error).__name__,
            )
            if retry_count >= self.settings.rabbitmq_max_retries:
                logger.error(
                    "Retry limit reached for dataset %s",
                    event.data.dataset_id,
                )
                await message.reject(requeue=False)
                return
            headers["etl-retry-count"] = retry_count + 1
            retry = Message(
                body=message.body,
                headers=headers,
                content_type=message.content_type or "application/json",
                message_id=message.message_id,
                type=message.type,
                delivery_mode=DeliveryMode.PERSISTENT,
            )
            try:
                await self._channel.default_exchange.publish(
                    retry,
                    routing_key=self.settings.rabbitmq_retry_queue,
                    mandatory=True,
                )
            except Exception:
                logger.exception("Could not publish ETL retry message")
                await message.nack(requeue=True)
                return
            await message.ack()
            return

        await message.ack()
