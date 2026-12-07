# Repository guide

## Components and data flow

- `ai-assistantservice` is the FastAPI application. The dataset routes pass uploaded files through a LangGraph workflow (`app/orchestration/graph.py`): load, profile, understand, select columns, recommend KPIs, and calculate results. `app/agents/state.py` defines the shared workflow state.
- After analysis, the dataset route exports selected columns, uploads the prepared CSV to MinIO, publishes a versioned `dataset.prepared` event to RabbitMQ, and registers dataset metadata and analysis results locally. Keep event contracts in `app/messaging/schemas.py` aligned with their publishers and consumers.
- Conversation routes use `DatasetChatService` to reload registered datasets and answer questions with analytics tools bound to the Ollama model. Conversation and dataset registries persist JSON under the configured data directory.
- `etl-service` is a separate CSV pipeline: Bronze ingestion adds source and ingestion metadata; Silver validates the e-commerce schema and writes rejected rows to quarantine; Gold adds `line_total`; analytics calculates revenue, order count, and average order value. Keep stage inputs and outputs compatible.
- `infrastructure/docker-compose.yml` provides RabbitMQ and MinIO; it does not start the FastAPI application.

## Commands

Tests use pytest and should be run from the corresponding service directory because imports and fixture paths are relative to that working directory.

From `ai-assistantservice`:

```powershell
python -m pip install -r requirements.txt
python -m pytest
python -m pytest tests\test_messaging_schema.py
python -m pytest tests\test_messaging_schema.py::test_dataset_prepared_event
docker build -t datamind-ai-assistant .
python -m uvicorn app.main:app --reload
```
The application reads settings from `.env` and environment variables; `app/config.py` defines the required service settings.

From `etl-service`:

```powershell
python -m pytest
python -m pytest tests\test_analytics.py
python -m pytest tests\test_analytics.py::test_calculate_kpis
```

## Repository-specific conventions

- Run Python commands from the service being changed. Both services expose modules under the top-level `app` package, and the ETL tests resolve their sample CSV using a path relative to `etl-service`.
- AI dataset processing stages communicate through `DatasetAgentState`; add workflow outputs there when introducing new state fields, and keep graph node inputs/outputs consistent with it.
- The AI service uses Pydantic settings loaded from the working directory's `.env`, Pydantic models for messaging contracts, and JSON files for local dataset and conversation registries. Preserve these boundaries when changing configuration, event payloads, or persistence.
- ETL stages are independent functions that accept source and output paths and return generated paths or KPI results. Follow the established stage ordering and keep invalid-row handling in Silver's quarantine output.
