import json
import pika
from app.config import settings
from app.storage import StorageClient
from app.transforms import transform_dataset
from app.loader import ETLLoader


class ETLConsumer:
    """
    Consumes processing events from RabbitMQ, downloads dataset from MinIO,
    applies ETL transformations, and loads the output.
    Designed with connection checks and fallbacks for local testing.
    """

    def __init__(self):
        self.storage = StorageClient()
        self.loader = ETLLoader()

    def process_message(self, dataset_path: str, required_columns: list = None) -> dict:
        """
        Core ETL execution pipeline triggered by an event message:
        1. Extract: Download CSV from MinIO
        2. Transform: Clean and validate dataset
        3. Load: Save processed output locally or to MinIO
        """
        print(f"[ETL] Extracting dataset from MinIO: {dataset_path}")
        df = self.storage.download_csv_to_dataframe(dataset_path)

        print("[ETL] Transforming dataset...")
        transformed_df = transform_dataset(df, required_columns=required_columns)

        file_name = dataset_path.split("/")[-1]
        if not file_name.endswith(".csv"):
            file_name = "processed_dataset.csv"

        print("[ETL] Loading processed dataset...")
        load_result = self.loader.save(transformed_df, file_name)

        return {
            "status": "success",
            "source_path": dataset_path,
            "rows_processed": len(transformed_df),
            "load_results": load_result
        }

    def start_consuming(self):
        """
        Start consuming messages from RabbitMQ queue.
        """
        credentials = pika.PlainCredentials(settings.rabbitmq_user, settings.rabbitmq_pass)
        parameters = pika.ConnectionParameters(
            host=settings.rabbitmq_host,
            port=settings.rabbitmq_port,
            credentials=credentials,
            heartbeat=600,
            blocked_connection_timeout=300
        )

        try:
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            channel.queue_declare(queue=settings.rabbitmq_queue, durable=True)

            print(f"[*] Waiting for messages on RabbitMQ queue '{settings.rabbitmq_queue}'. To exit press CTRL+C")

            def callback(ch, method, properties, body):
                try:
                    payload = json.loads(body.decode("utf-8"))
                    dataset_path = payload.get("dataset_path") or payload.get("file_path")
                    required_columns = payload.get("required_columns")

                    if not dataset_path:
                        print("[Error] Received message without dataset_path.")
                        ch.basic_ack(delivery_tag=method.delivery_tag)
                        return

                    self.process_message(dataset_path, required_columns)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    print("[*] ETL job completed and acknowledged.")
                except Exception as e:
                    print(f"[Error] Processing ETL job: {e}")
                    # Negative acknowledgment or requeue logic can be added here
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=settings.rabbitmq_queue, on_message_callback=callback)
            channel.start_consuming()

        except Exception as e:
            print(f"[Warning] RabbitMQ connection failed or interrupted: {e}. Running in standalone/offline mode.")
