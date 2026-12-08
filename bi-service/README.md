# DataMind BI Service

The BI Service is an independent FastAPI service for descriptive and diagnostic analytics over CSV datasets stored in Silo (MinIO-compatible object storage). It does not own dataset cleaning or transformation, and does not implement predictive or AutoML features.

## Run locally

From `bi-service`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `S3_ACCESS_KEY` and `S3_SECRET_KEY` in `.env` to the credentials configured for Silo. Use `S3_ENDPOINT=localhost:9000` outside Docker, or `S3_ENDPOINT=minio:9000` when the service shares a Docker network with Silo.
Set `CORS_ORIGINS` to a comma-separated allowlist of browser origins (the local frontend defaults to `http://localhost:5173`).

Start the API (use port `8002` when running alongside the AI Assistant on port `8000`):

```powershell
python -m uvicorn app.main:app --reload --port 8002
```

The health endpoint is `GET /health`; FastAPI's interactive API documentation is available at `/docs`.

## API

Register a dataset before calling analytical endpoints. The storage object key may be supplied by the caller, or omitted to use `PROCESSED_OBJECT_KEY_TEMPLATE`.

```http
POST /api/v1/datasets/register
Content-Type: application/json
```

```json
{
  "dataset_id": "sales-2026",
  "storage": {
    "provider": "minio",
    "bucket": "datamind-datasets",
    "object_key": "processed/sales-2026/processed_dataset.csv"
  },
  "metadata": {
    "source": "etl-service"
  }
}
```

Dataset IDs are limited to letters, digits, dots, underscores, and hyphens. The service downloads and validates the CSV during registration, then records only storage metadata in `DATA_DIR/dataset_registry.json`. It downloads the current object again for each analysis request; it does not retain dataset contents in the registry.

Available analytical endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/datasets/{dataset_id}/overview` | Rows, columns, inferred dtypes, missing values, numeric statistics, and registration metadata |
| `POST /api/v1/datasets/{dataset_id}/kpis` | Sum, average, count, minimum, maximum, distinct count, percentage, and period-over-period growth |
| `POST /api/v1/datasets/{dataset_id}/aggregate` | Group-by aggregations with sorting and limits |
| `POST /api/v1/datasets/{dataset_id}/trends` | Daily, weekly, monthly, or yearly aggregations |
| `GET /api/v1/datasets/{dataset_id}/report` | Numeric KPI summaries, top categorical values, and monthly trends for detected date columns |

Example KPI request:

```json
{
  "definitions": [
    {"name": "total_revenue", "operation": "sum", "column": "revenue"},
    {"name": "order_count", "operation": "count"}
  ]
}
```

For a `percentage` KPI, provide `numerator_column` and `denominator_column`; the service returns `100 * sum(numerator) / sum(denominator)`. A `growth_rate` KPI compares the latest two non-empty periods and returns the percentage change relative to the earlier period.

Example aggregate request:

```json
{
  "group_by": ["product"],
  "metrics": [
    {"name": "revenue", "operation": "sum", "column": "revenue"}
  ],
  "sort_by": "revenue",
  "sort_order": "desc",
  "limit": 20
}
```
For `count`, omitting `column` counts rows in each group; providing it counts non-missing values in that column.

Example trend request:

```json
{
  "date_column": "order_date",
  "interval": "monthly",
  "metrics": [
    {"name": "revenue", "operation": "sum", "column": "revenue"}
  ]
}
```

All analytical responses are structured JSON. Unknown columns and invalid date data return HTTP 422, unregistered or missing Silo datasets return HTTP 404, and datasets over `MAX_DATASET_SIZE_MB` return HTTP 413.

## Tests

From `bi-service`:

```powershell
python -m pytest
python -m pytest tests\test_analytics.py
python -m pytest tests\test_analytics.py::test_calculate_kpis_and_growth
python -m pytest tests\test_api.py
```

## Docker

Build and run the container from `bi-service`:

```powershell
docker build -t datamind-bi-service .
docker run --rm -p 8000:8000 --env-file .env `
  -e S3_ENDPOINT=host.docker.internal:9000 `
  -v bi-service-data:/app/data datamind-bi-service
```

The command above reaches a host-running Silo from Docker Desktop. When the BI Service shares a Docker network with Silo, attach it to that network and configure `S3_ENDPOINT=minio:9000`. The existing infrastructure Compose file starts RabbitMQ and Silo but does not define a shared BI Service network or an ETL storage contract.
