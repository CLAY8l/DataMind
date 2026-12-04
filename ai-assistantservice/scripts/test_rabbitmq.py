
import asyncio
import os

import aio_pika
from dotenv import load_dotenv

from app.messaging.publisher import RabbitMQPublisher
from app.messaging.schemas import (
    DatasetPreparedEvent,
    PreparedDatasetData,
    StorageInfo,
)

load_dotenv()


async def main():
    rabbitmq_url = os.getenv("RABBITMQ_URL")

    # Prepare a temporary queue to receive the test event.
    connection = await aio_pika.connect_robust(rabbitmq_url)

    try:
        channel = await connection.channel()

        exchange = await channel.declare_exchange(
            "datamind.events",
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )

        queue = await channel.declare_queue(
            "datamind.test.dataset-prepared",
            durable=False,
            auto_delete=True,
        )

        await queue.bind(exchange, routing_key="dataset.prepared")

        # Create a sample event using our existing schema.
        event = DatasetPreparedEvent(
            data=PreparedDatasetData(
                dataset_id="test-dataset-001",
                storage=StorageInfo(
                    bucket=os.getenv("S3_BUCKET", "datamind-datasets"),
                    object_key="test/test-dataset-001/prepared_dataset.csv",
                ),
                rows=1,
                columns=1,
            )
        )

        # Publish the event.
        publisher = RabbitMQPublisher()
        await publisher.publish_dataset_prepared(event)

        # Retrieve the published event.
        message = await queue.get(timeout=5, fail=False)

        if message is None:
            raise RuntimeError("Test event was not received")

        async with message.process():
            print("RabbitMQ publishing successful!")
            print(message.body.decode("utf-8"))

    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
