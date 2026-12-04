
import aio_pika
from aio_pika import DeliveryMode, Message

from app.config import settings
from app.messaging.schemas import DatasetPreparedEvent


class RabbitMQPublisher:

    def __init__(self):
        self.url = settings.rabbitmq_url
        self.exchange_name = "datamind.events"
        self.routing_key = "dataset.prepared"

    async def publish_dataset_prepared(
        self,
        event: DatasetPreparedEvent,
    ) -> None:
        connection = await aio_pika.connect_robust(self.url)

        try:
            channel = await connection.channel()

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

        finally:
            await connection.close()
