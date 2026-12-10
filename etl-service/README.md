# DataMind ETL Service

The ETL Service is an independent Python 3.12 worker and FastAPI API. It
consumes `dataset.prepared` from RabbitMQ, runs local Python
transformations, stores stage outputs in Silo/MinIO, and registers the Gold
CSV with the BI Service. The worker does not need the AI Assistant after event
publication; status requests use it for authenticated ownership verification.
The service does not depend on Airflow, Prefect, Dagster, or a database.

## Architecture

```text
RabbitMQ consumer -> Pipeline -> Bronze -> Silver -> Gold -> MinIO -> BI API
                         |                                |
                         +-- per-dataset manifest --------+
```

`app/messaging/consumer.py` owns queue topology, validation, acknowledgement,
bounded retry, and dead-letter routing. `app/pipeline.py` coordinates stages
and records status. Transformation functions remain in `bronze.py`, `silver.py`,
`gold.py`, and `analytics.py`; MinIO and BI HTTP code are isolated under
`storage/` and `integrations/`. `app/main.py` starts the consumer with the FastAPI lifespan and exposes
`/health`, `/ready`, and an authenticated
`GET /api/v1/pipelines/{dataset_id}` status endpoint.

The status endpoint reads `etl/{dataset_id}/manifest.json` from Silo. It
forwards the caller's Bearer token to the AI Assistant's authenticated dataset
access check before returning a manifest, so dataset ownership is verified by
the service that owns the dataset registry. Configure
`ETL_AI_SERVICE_BASE_URL` to an address reachable from the ETL process. Existing
manifests remain readable; optional fields absent from older manifests are
omitted from the response.

Browser access is restricted by `ETL_CORS_ORIGINS`, a comma-separated list of
explicit frontend origins. It defaults to `http://localhost:5173` and does not
allow wildcard origins or credentialed cross-origin requests. Configure the
production frontend origin(s) in deployment.

The status endpoint returns 200 with the available manifest fields, 401 for a
missing/invalid access token, 403 when the user does not own the dataset, 404
when an owned dataset has no manifest, 502 for malformed stored manifests, and
503 when the ownership or Silo service is unavailable. Legacy manifests are
accepted; missing optional metrics are omitted.

## Directory structure

```text
app/
  analytics.py
  bronze.py
  config.py
  gold.py
  logging_config.py
  main.py
  pipeline.py
  silver.py
  integrations/bi_client.py
  messaging/{consumer.py,schemas.py}
  storage/minio_client.py
tests/
  test_*.py
  unit/
Dockerfile
requirements.txt
```

## Event and queue behavior

The consumer validates the Assistant's Pydantic-compatible JSON event:
`event_id`, `event_type`, `event_version`, `occurred_at`, `source`, and
`data.{dataset_id,file_name,file_format,storage,rows,columns}`. It accepts CSV
and MinIO storage metadata and downloads using the event's exact bucket and
object key.

Defaults are durable topic exchange `datamind.events`, routing key
`dataset.prepared`, and durable queue `datamind.etl.dataset-prepared`.
Transient failures are republished persistently to
`datamind.etl.dataset-prepared.retry`; after the configured TTL the broker
routes them back to the main exchange. The consumer acknowledges the original
only after confirmed retry publication. After the configured retry count,
or for invalid/permanent data, it rejects without requeue; the main queue's
dead-letter exchange routes the message to durable queue
`datamind.etl.dataset-prepared.dlq`. Invalid event JSON is dead-lettered
immediately. RabbitMQ connections use `aio-pika` robust recovery.

Processing is idempotent for sequential redelivery: stage keys and the
completion manifest are deterministic by `dataset_id`, and the BI registry
overwrites metadata keyed by that same ID. A crash after BI registration but
before the final manifest can safely repeat registration of the same Gold
object. This is not a distributed lock or exactly-once guarantee; run one ETL
replica per queue until a distributed claim/lease is added.

Provision a dedicated RabbitMQ ETL identity; do not use the infrastructure
administrator account. It needs permission to declare/bind the configured
exchange and queues, consume the main queue, and publish to the retry queue.
See `infrastructure/README.md` for the identity boundaries.

## Storage keys and transformations

Outputs use the configured `ETL_MINIO_BUCKET`:

| Stage | Object key |
|---|---|
| Raw Bronze copy | `bronze/{dataset_id}/raw/{file_name}` |
| Enriched Bronze CSV | `bronze/{dataset_id}/enriched.csv` |
| Bronze event metadata | `bronze/{dataset_id}/metadata.json` |
| Silver clean CSV | `silver/{dataset_id}/cleaned.csv` |
| Silver quality metrics | `silver/{dataset_id}/quality.json` |
| Quarantine CSV | `quarantine/{dataset_id}/rejected.csv` |
| Gold BI CSV | `gold/{dataset_id}/processed_dataset.csv` |
| Job status/output manifest | `etl/{dataset_id}/manifest.json` |

Bronze stores the downloaded CSV byte-for-byte, plus a separate metadata sidecar
and a metadata-enriched derived CSV. Silver normalizes headers, infers types
from up to 1,000 valid sample rows, tracks missing values, quarantines invalid
row widths/conversions and exact duplicate rows with reasons, and writes
quality counts. Rows sharing `order_id` are retained. For the recognized
e-commerce columns, negative prices, non-positive quantities, and discounts
outside `[0,1]` are quarantined. Gold preserves columns and adds `line_total`
only when `unit_price`, `quantity`, and `discount` all exist. Revenue/order
KPIs are generated only when `order_id` and `line_total` exist.

Files are downloaded and transformed in a temporary directory, streamed to
disk by MinIO, and removed after processing. Input size and row count are
bounded by configuration.

Rows with a field-count mismatch are quarantined. A CSV syntax error that
prevents the parser from identifying record boundaries fails the dataset
permanently; the untouched Bronze copy remains available and the event is
dead-lettered rather than silently dropping the remaining bytes.

## BI handoff

After uploading Gold, the service sends `POST /api/v1/datasets/register` with
the BI Service's actual request model:

```json
{
  "dataset_id": "dataset-id",
  "storage": {
    "provider": "minio",
    "bucket": "datamind-datasets",
    "object_key": "gold/dataset-id/processed_dataset.csv"
  },
  "metadata": {
    "event_id": "event-uuid",
    "file_format": "csv"
  }
}
```

`metadata` additionally carries quality metrics, profile, and applicable KPIs.
The BI API downloads this object and stores metadata in its own registry. Its
registry is keyed by `dataset_id`, so repeating registration does not create a
second entry. BI is not part of the current infrastructure Compose file; set
`ETL_BI_SERVICE_BASE_URL` to an address reachable from the ETL container. Network
errors and 5xx responses are retried; 4xx responses are treated as permanent.

## Configuration

`ETL_` environment variables are read by Pydantic Settings from the process
environment or `.env`. `.env.example` contains placeholders only.

| Variable | Purpose |
|---|---|
| `ETL_RABBITMQ_URL` | Broker URL and ETL runtime identity |
| `ETL_RABBITMQ_EXCHANGE`, `ETL_RABBITMQ_QUEUE`, `ETL_RABBITMQ_ROUTING_KEY` | Input topology |
| `ETL_RABBITMQ_RETRY_QUEUE`, `ETL_RABBITMQ_DEAD_LETTER_EXCHANGE`, `ETL_RABBITMQ_DEAD_LETTER_QUEUE` | Failure topology |
| `ETL_RABBITMQ_MAX_RETRIES`, `ETL_RABBITMQ_RETRY_DELAY_MS`, `ETL_RABBITMQ_PREFETCH` | Bounded retry and concurrency |
| `ETL_MINIO_ENDPOINT`, `ETL_MINIO_ACCESS_KEY`, `ETL_MINIO_SECRET_KEY` | Silo connection |
| `ETL_MINIO_BUCKET`, `ETL_MINIO_SECURE` | Output bucket and TLS mode |
| `ETL_BI_SERVICE_BASE_URL`, `ETL_BI_TIMEOUT_SECONDS`, `ETL_BI_MAX_RETRIES` | BI handoff |
| `ETL_AI_SERVICE_BASE_URL`, `ETL_AI_SERVICE_TIMEOUT_SECONDS` | Authenticated dataset ownership checks for status requests |
| `ETL_CORS_ORIGINS` | Comma-separated explicit browser origins allowed to call the ETL API |
| `ETL_TEMP_DIR`, `ETL_MAX_DATASET_SIZE_MB`, `ETL_MAX_GOLD_SIZE_MB`, `ETL_MAX_ROWS` | Local processing bounds |
| `ETL_LOG_LEVEL` | Application log threshold |

Create a separate MinIO identity with read access to prepared input objects,
write access to the stage prefixes above, and the bucket-level permission
required by the readiness check. Do not use the Silo root identity. Create the
bucket out of band; ETL never provisions buckets.

## Run and test

Local run (from this directory):

```powershell
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Replace placeholders and ensure RabbitMQ, MinIO, and BI are reachable.
python -m uvicorn app.main:app --reload --port 8003
python -m pytest
```

Compose run (from repository root):

```powershell
docker compose -f infrastructure/docker-compose.yml up --build etl-service
```

Set the ETL runtime identity variables in `infrastructure/.env` after
provisioning the RabbitMQ and Silo identities. The Compose health check calls
`/ready`, which checks broker connectivity and that the configured MinIO
bucket exists. `/health` only indicates that the API process is running.

## Troubleshooting

- **Readiness remains unavailable:** check the ETL RabbitMQ URL/permissions and
  that the configured Silo bucket exists and is accessible.
- **Messages enter the DLQ:** inspect the failure manifest under
  `etl/{dataset_id}/manifest.json`; permanent schema/data errors and exhausted
  retries are dead-lettered.
- **BI registration fails:** verify `ETL_BI_SERVICE_BASE_URL` from the container
  network and ensure BI's Silo identity can read the Gold prefix. BI's existing
  maximum download size must also accommodate the Gold output; ETL defaults to
  a 90 MiB Gold cap against BI's current 100 MiB default.
- **Status requests return 401/403:** ensure the browser has a valid DataMind
  access token and the authenticated user owns the dataset in the AI Assistant
  registry.
- **Status requests fail from the browser:** verify the frontend origin is
  listed in `ETL_CORS_ORIGINS` and `ETL_AI_SERVICE_BASE_URL` is reachable from
  the ETL container.
- **No messages arrive:** verify the Assistant publisher and ETL share the
  broker/vhost and that the exchange/routing key match exactly.

## Limitations

The service deliberately does not include PostgreSQL job state, multi-replica
distributed locking, exactly-once delivery, or an ETL completion event
publisher. The MinIO manifest is the durable status record. Keep a single active
consumer per queue and configure BI/Silo download limits consistently.
The existing BI registration route has no service-authentication dependency;
restrict it to trusted internal networking until the BI API contract supports
service credentials or mutual TLS.
