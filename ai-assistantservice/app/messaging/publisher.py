
import asyncio
import logging

import aio_pika
from aio_pika import DeliveryMode, Message

from app.config import settings
from app.messaging.schemas import DatasetPreparedEvent


logger = logging.getLogger(__name__)


class RabbitMQPublisher:

    def __init__(self):
        self._url = settings.rabbitmq_url
        self.exchange_name = "datamind.events"
        self.routing_key = "dataset.prepared"

    async def publish_dataset_prepared(
        self,
        event: DatasetPreparedEvent,
    ) -> None:
        connection = await aio_pika.connect_robust(
            self._url.get_secret_value(),
            timeout=settings.rabbitmq_connect_timeout_seconds,
        )

        try:
            async with asyncio.timeout(settings.rabbitmq_publish_timeout_seconds):
                channel = await connection.channel(
                    publisher_confirms=True,
                    on_return_raises=True,
                )
                exchange = await channel.declare_exchange(
                    self.exchange_name,
                    aio_pika.ExchangeType.TOPIC,
                    durable=True,
                )
                message = Message(
                    body=event.model_dump_json().encode("utf-8"),
                    content_type="application/json",
                    delivery_mode=DeliveryMode.PERSISTENT,
                    message_id=str(event.event_id),
                    type=event.event_type,
                )
                await exchange.publish(
                    message,
                    routing_key=self.routing_key,
                    mandatory=True,
                )
        except Exception as error:
            logger.error(
                "RabbitMQ publish failed for event %s (%s)",
                event.event_id,
                type(error).__name__,
            )
            raise
        finally:
            try:
                async with asyncio.timeout(settings.rabbitmq_close_timeout_seconds):
                    await connection.close()
            except Exception as error:
                logger.error(
                    "RabbitMQ connection close failed (%s)",
                    type(error).__name__,
                )
