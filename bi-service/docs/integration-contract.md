# Storage and integration contract

The BI Service accepts dataset registration through `POST /api/v1/datasets/register`; callers supply the dataset ID and, when the object does not use the configured default, its Silo bucket and object key. The service supports CSV only and infers its schema with Pandas. It does not subscribe to RabbitMQ or assume an ETL event payload.

The configured fallback key is `processed/{dataset_id}/processed_dataset.csv`, controlled by `PROCESSED_OBJECT_KEY_TEMPLATE`. This is a configurable integration assumption, not a confirmed ETL contract: the current `etl-service` contains local CSV processing functions and tests but no Silo uploader or published output schema.

The AI Assistant's existing `dataset.prepared` event is defined in `ai-assistantservice/app/messaging/schemas.py`. Its storage metadata names `prepared/{dataset_id}/prepared_dataset.csv`, which is a prepared input rather than a verified ETL output. Consumers should pass the actual processed-object metadata to the BI registration endpoint instead of treating that event as the ETL completion contract.

Credentials are supplied through `S3_ACCESS_KEY` and `S3_SECRET_KEY`, following the AI Assistant's existing S3 setting names; they are not stored in dataset registry entries. The JSON registry is intended for a single BI Service instance with a persistent `DATA_DIR` volume. Multi-instance deployments should replace it with shared metadata persistence before scaling out.

## Analytical engine choice

The initial implementation uses Pandas and NumPy because the API loads one bounded CSV object per request and performs in-memory descriptive analytics. `MAX_DATASET_SIZE_MB` bounds downloads. DuckDB is not added as a dependency until query workloads or dataset sizes justify SQL scans, joins, or out-of-core execution.
