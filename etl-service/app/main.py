import time
import sys
from app.consumer import ETLConsumer
from app.config import settings


def main():
    print(f"[*] Starting DataMind ETL Service...")
    print(f"[*] Load Mode: {settings.etl_load_mode}")
    print(f"[*] RabbitMQ Host: {settings.rabbitmq_host}:{settings.rabbitmq_port} (Queue: {settings.rabbitmq_queue})")
    print(f"[*] MinIO Endpoint: {settings.minio_endpoint} (Bucket: {settings.minio_bucket_name})")

    consumer = ETLConsumer()

    try:
        # Start consuming messages from RabbitMQ queue
        consumer.start_consuming()
    except KeyboardInterrupt:
        print("\n[!] ETL Service stopped by user (KeyboardInterrupt). Exiting gracefully...")
        sys.exit(0)
    except Exception as e:
        print(f"[Error] ETL Service encountered a fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
