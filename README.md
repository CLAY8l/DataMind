<div align="center">

# DataMind

**From raw datasets to prepared data and business insights.**

A multi-service analytics platform with AI-assisted data preparation, a CSV processing pipeline, and descriptive BI APIs.

[![License](https://img.shields.io/badge/license-[PLACEHOLDER]-lightgrey)](LICENSE)
[![Version](https://img.shields.io/badge/version-[PLACEHOLDER]-blue)](#)
[![Last commit](https://img.shields.io/github/last-commit/CLAY8l/DataMind)](https://github.com/CLAY8l/DataMind/commits/main)
[![Stars](https://img.shields.io/github/stars/CLAY8l/DataMind)](https://github.com/CLAY8l/DataMind/stargazers)
![Tech stack](https://img.shields.io/badge/tech%20stack-Python%20%7C%20TypeScript%20%7C%20React-blue)

[Explore the code](https://github.com/CLAY8l/DataMind) · [Report an issue](https://github.com/CLAY8l/DataMind/issues)

</div>

## About

DataMind brings dataset preparation, processing, and business analysis into one platform. Its independent services handle authentication, AI-assisted dataset preparation and conversations, CSV ETL, and descriptive analytics. A React dashboard connects to those APIs, while PostgreSQL stores application metadata and Silo (MinIO-compatible storage) holds dataset files.

This split keeps file contents out of the metadata database and lets each service own a specific part of the workflow. The APIs are independently run services; the included Docker Compose configuration provides local infrastructure and selected services, not the complete application.

## Demo

> **[PLACEHOLDER: Add a dashboard screenshot or short GIF.]**
>
> `![DataMind dashboard](docs/assets/datamind-dashboard.png)`

Replace the example path with a real image or GIF URL before publishing a demo.

## Key Features

- **AI-assisted dataset workflow:** upload and prepare datasets through the AI Assistant, with dataset metadata and conversations persisted by the service.
- **CSV processing pipeline:** the ETL service consumes `dataset.prepared` events, transforms CSV data through Bronze, Silver, and Gold stages, and records execution manifests in Silo.
- **Descriptive analytics:** the BI service provides dataset overviews, KPIs, grouped aggregates, time trends, and reports for registered CSV data.
- **Dashboard:** a React and TypeScript frontend connects to the Auth, AI Assistant, BI, and ETL APIs.
- **Authentication:** the Auth service supports registration, login, JWT access tokens, rotating HttpOnly refresh cookies, logout, and password recovery when SMTP is configured.
- **Object-based file storage:** dataset objects and ETL outputs are stored in Silo; PostgreSQL stores structured metadata.
- **Service-level API docs:** FastAPI's interactive documentation is available at each running API's `/docs` path.

## Tech Stack

| Category | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Recharts |
| APIs and workers | Python, FastAPI, Uvicorn, Pydantic |
| AI and orchestration | Ollama, LangChain, LangGraph |
| Data and analytics | PostgreSQL, SQLAlchemy, Alembic, Pandas, NumPy |
| Messaging and files | RabbitMQ, Silo (MinIO-compatible object storage), `aio-pika`, MinIO client |
| Tests and quality | pytest, Vitest, Testing Library, ESLint |
| Local infrastructure | Docker Compose |

## Table of Contents

- [About](#about)
- [Demo](#demo)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [API and Configuration Reference](#api-and-configuration-reference)
- [Project Structure](#project-structure)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Contact and Acknowledgements](#contact-and-acknowledgements)

## Getting Started

### Prerequisites

- Node.js and npm for the frontend.
- Python 3.12 for the ETL service; use a compatible Python version for the other Python services.
- Docker Compose for the included local PostgreSQL, RabbitMQ, Silo, Auth, and ETL services.
- A running Ollama instance and the configured model when using the AI Assistant.
- PostgreSQL, RabbitMQ, and Silo configured with the service credentials and bucket described in the [infrastructure guide](infrastructure/README.md).

### Configure environment files

Each component has its own environment example. Copy only the examples for the components you plan to run, then replace the sample credentials and endpoints with values for your setup.

```bash
cp frontend/.env.example frontend/.env
cp infrastructure/.env.example infrastructure/.env
cp ai-assistantservice/.env.example ai-assistantservice/.env
cp auth-service/.env.example auth-service/.env
cp bi-service/.env.example bi-service/.env
cp etl-service/.env.example etl-service/.env
```

The frontend environment file contains the API base URLs:

```dotenv
VITE_AI_ASSISTANT_API_URL=http://localhost:8000
VITE_BI_API_URL=http://localhost:8002
VITE_AUTH_API_URL=http://localhost:8001
VITE_ETL_API_URL=http://localhost:8003
```

Use the per-service examples as the source of truth for backend settings. In particular, generate secrets, set valid database and object-store credentials, provision the `datamind-datasets` bucket and RabbitMQ identities, and configure Ollama. Do not commit `.env` files or use infrastructure administrator credentials as application credentials. The root `.env.example` is a generic template; it is not a replacement for the service-specific examples.

For host-run services connecting to PostgreSQL in the included Compose stack, check the host port mapping in `infrastructure/docker-compose.yml` (host port `5433` maps to container port `5432`). Services running inside the Compose network use `postgres:5432`.

### Start local infrastructure

The Compose file does not start the AI Assistant, BI service, or frontend. Provision the database roles, RabbitMQ identities, Silo bucket, and required environment variables first; see the [infrastructure guide](infrastructure/README.md) and [PostgreSQL provisioning guide](infrastructure/postgres/README.md).

```bash
docker compose -f infrastructure/docker-compose.yml up --build
```

### Start the frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite development server prints the local URL when it starts (normally `http://localhost:5173`). Available frontend scripts are `npm run dev`, `npm run build`, `npm run test`, `npm run test:watch`, and `npm run lint`.

### Run backend services individually

After configuring the corresponding `.env` file and ensuring its dependencies are available, run each service in its own terminal. For example, the AI Assistant:

```bash
cd ai-assistantservice
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The BI and ETL services use the same Uvicorn entry point pattern:

```bash
cd bi-service
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8002
```

```bash
cd etl-service
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --port 8003
```

The Auth service requires database setup and an explicit Alembic migration before serving requests. Follow its [setup guide](auth-service/README.md); keep `MIGRATION_DATABASE_URL` limited to the operator migration process. These commands do not configure external services or create database roles, RabbitMQ identities, or Silo buckets for you.

## Usage

Once the BI service is running, register a CSV already uploaded to Silo. The bucket and object key must point to the actual CSV object:

```bash
curl -X POST http://localhost:8002/api/v1/datasets/register \
  -H 'Content-Type: application/json' \
  -d '{
    "dataset_id": "sales-2026",
    "storage": {
      "provider": "minio",
      "bucket": "datamind-datasets",
      "object_key": "processed/sales-2026/processed_dataset.csv"
    },
    "metadata": {"source": "example"}
  }'
```

Request an overview and KPI results for the registered dataset:

```bash
curl http://localhost:8002/api/v1/datasets/sales-2026/overview
```

```bash
curl -X POST http://localhost:8002/api/v1/datasets/sales-2026/kpis \
  -H 'Content-Type: application/json' \
  -d '{
    "definitions": [
      {"name": "total_revenue", "operation": "sum", "column": "revenue"},
      {"name": "order_count", "operation": "count"}
    ]
  }'
```

The example assumes the CSV contains a `revenue` column. Explore each service's interactive API documentation at `http://localhost:<service-port>/docs` for request schemas and other routes.

## API and Configuration Reference

### Service endpoints

| Service | Default port | Example routes |
| --- | ---: | --- |
| AI Assistant | `8000` | Dataset analysis/upload: `POST /api/v1/datasets/analyze`; conversation and dataset routes are documented at `/docs`. |
| Auth | `8001` | `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout`; `GET /api/v1/auth/me`; password recovery routes are listed in the [Auth guide](auth-service/README.md). |
| BI | `8002` | `POST /api/v1/datasets/register`; dataset `overview`, `kpis`, `aggregate`, `trends`, and `report` routes. |
| ETL | `8003` | `GET /health`, `GET /ready`, and authenticated `GET /api/v1/pipelines/{dataset_id}`. |
| Frontend | `5173` | Vite development server. |

The Auth API owns authentication, and the AI Assistant validates access tokens and scopes its dataset and conversation operations to the authenticated user. The BI API currently does not provide user/tenant authorization. The frontend stores saved dataset metadata and conversation IDs in user-scoped browser local storage; backend dataset and conversation listing APIs are not available.

### Environment files

| Component | Environment example | Key settings |
| --- | --- | --- |
| Frontend | [`frontend/.env.example`](frontend/.env.example) | `VITE_AI_ASSISTANT_API_URL`, `VITE_BI_API_URL`, `VITE_AUTH_API_URL`, `VITE_ETL_API_URL` |
| AI Assistant | [`ai-assistantservice/.env.example`](ai-assistantservice/.env.example) | `DATABASE_URL`, `AUTH_SERVICE_BASE_URL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `RABBITMQ_URL`, `S3_*`, `CORS_ORIGINS` |
| Auth | [`auth-service/.env.example`](auth-service/.env.example) | `DATABASE_URL`, `JWT_SECRET`, token lifetimes, cookie settings, `CORS_ORIGINS`, optional `SMTP_*` |
| BI | [`bi-service/.env.example`](bi-service/.env.example) | `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET`, `MAX_DATASET_SIZE_MB` |
| ETL | [`etl-service/.env.example`](etl-service/.env.example) | `ETL_RABBITMQ_*`, `ETL_MINIO_*`, service URLs, CORS and processing limits |
| Local infrastructure | [`infrastructure/.env.example`](infrastructure/.env.example) | PostgreSQL bootstrap and runtime credentials, `AUTH_JWT_SECRET`, RabbitMQ and Silo credentials, ETL runtime settings |

See the linked files for the complete variable names and defaults. Use separate, least-privilege runtime credentials; do not use database, RabbitMQ, or Silo bootstrap accounts in application services.

## Project Structure

```text
.
├── ai-assistantservice/       # AI API, dataset workflow, conversations, LLM and messaging
│   ├── app/                   # FastAPI app, routes, agents, orchestration and storage
│   ├── scripts/               # RabbitMQ diagnostic
│   └── tests/                 # AI Assistant tests
├── auth-service/              # Authentication API and PostgreSQL migrations
│   ├── app/                   # Auth routes, security, models and settings
│   ├── migrations/            # Alembic migration history
│   └── tests/                 # Auth tests
├── bi-service/                # CSV registry and descriptive analytics API
│   ├── app/                   # API, analytics, schemas and storage
│   ├── docs/                  # BI integration contract
│   └── tests/                 # BI tests
├── docs/                      # Architecture design and database documentation
├── etl-service/               # Event-driven CSV processing and status API
│   ├── app/                   # Bronze/Silver/Gold pipeline, messaging and integrations
│   └── tests/                 # ETL tests
├── frontend/                  # React + TypeScript web application
│   └── src/                   # Pages, components, routes, contexts and API clients
├── infrastructure/            # Local Compose stack and PostgreSQL runbooks
│   └── postgres/              # Role provisioning SQL and database guide
├── CONTRIBUTING.md            # Branching, pull request and commit conventions
└── README.md
```

## Roadmap

These are potential next steps based on current repository limitations; they are not all implemented or committed project plans.

- [ ] Add backend APIs for listing datasets and conversations across devices.
- [ ] Add user/tenant authorization to the BI API.
- [ ] Add a distributed claim or lease before running multiple ETL consumers on one queue.
- [ ] Add a real product screenshot or demo GIF.
- [ ] Publish the project's intended version and license.

## Contributing

Contributions are welcome. Read the [contribution guide](CONTRIBUTING.md) before opening a change. Use a task-specific branch (`feature/`, `fix/`, `docs/`, `refactor/`, `test/`, or `setup/`), follow the `type: short description` commit format, and open a pull request against `main`. Include relevant tests and avoid committing credentials.

## License

**No `LICENSE` file or declared license was found in the repository.** The license badge and project licensing are therefore marked `[PLACEHOLDER]`. Add the intended license before redistributing this project.

## Contact and Acknowledgements

- **Maintainer:** [@CLAY8l](https://github.com/CLAY8l)
- **Issues:** [GitHub Issues](https://github.com/CLAY8l/DataMind/issues)
- **Contact email or community link:** [PLACEHOLDER]
- **Acknowledgements:** [PLACEHOLDER: Add contributors, datasets, or other acknowledgements.]
