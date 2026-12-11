 <div align="center">

# DataMind

### From Raw Data to Prepared Datasets and Business Insights

**An AI-assisted, event-driven, distributed data analytics platform.**

DataMind brings together intelligent dataset preparation, automated ETL processing, data quality validation, and descriptive business intelligence through independently developed services.

[![License](https://img.shields.io/badge/license-not%20declared-lightgrey)](LICENSE)
[![Version](https://img.shields.io/badge/version-under%20development-blue)](#roadmap)
[![Last Commit](https://img.shields.io/github/last-commit/CLAY8l/DataMind)](https://github.com/CLAY8l/DataMind/commits/main)
[![GitHub Stars](https://img.shields.io/github/stars/CLAY8l/DataMind)](https://github.com/CLAY8l/DataMind/stargazers)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

[Explore the Repository](https://github.com/CLAY8l/DataMind) · [Report an Issue](https://github.com/CLAY8l/DataMind/issues)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [End-to-End Workflow](#end-to-end-workflow)
- [Microservices](#microservices)
- [Data Processing Pipeline](#data-processing-pipeline)
- [Technology Stack](#technology-stack)
- [Data Storage and Messaging](#data-storage-and-messaging)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Testing and Quality Assurance](#testing-and-quality-assurance)
- [Security](#security)
- [Current Limitations](#current-limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

---

## Overview

DataMind is a distributed data analytics platform designed to simplify the journey from raw datasets to meaningful business insights.

It combines AI-assisted dataset understanding, event-driven ETL processing, object-based storage, and descriptive business intelligence in a unified web application.

Rather than implementing every operation inside a single backend, DataMind separates its responsibilities into independent services. Each service handles a specific domain and communicates with other services through REST APIs or asynchronous messaging.

The platform uses a React and TypeScript frontend, Python-based FastAPI services, PostgreSQL for structured application data, RabbitMQ for event communication, and Silo (MinIO-compatible object storage) for datasets and processing artifacts.

The AI Assistant uses large language models through Ollama, LangChain, and LangGraph to interpret datasets, identify relevant columns, recommend analytical indicators, and support natural-language questions.

Data transformations, validation, profiling, and KPI calculations are performed through deterministic Python-based processing rather than relying on an LLM to calculate or modify data.

### Project Scope

DataMind currently focuses on:

- AI-assisted dataset understanding and preparation.
- Event-driven CSV processing.
- Data cleaning, validation, and quality management.
- Descriptive analytics and KPI calculation.
- Interactive business intelligence dashboards.
- Authentication and application-level user management.

**The current scope is descriptive analytics, not predictive machine learning or automated model training.**

---

## Problem Statement

Organizations frequently receive data in different formats and levels of quality. Before this data can support decision-making, it must be understood, cleaned, transformed, and analyzed.

These tasks can require significant technical knowledge and manual effort.

DataMind addresses this challenge by providing a unified workflow in which users can:

1. Upload a dataset.
2. Understand its structure and contents with AI assistance.
3. Identify relevant analytical columns.
4. Prepare the dataset for processing.
5. Execute a structured ETL pipeline.
6. Generate descriptive KPIs and analytics.
7. Explore the results through interactive dashboards.

The objective is to make data preparation and business analysis more accessible while maintaining a modular and extensible architecture.

---

## Project Objectives

### Functional Objectives

- Provide user registration and authentication.
- Allow users to upload supported datasets.
- Analyze dataset structures and data characteristics.
- Use AI to recommend relevant columns and analytical indicators.
- Prepare datasets for downstream processing.
- Execute asynchronous ETL workflows.
- Validate and transform data through multiple processing stages.
- Store datasets and processing artifacts in object storage.
- Calculate descriptive KPIs and grouped analytics.
- Display analytical results through a web dashboard.
- Support report generation and data exports.

### Technical Objectives

- Implement independent backend microservices.
- Use REST APIs for frontend-to-backend communication.
- Use RabbitMQ for asynchronous service communication.
- Separate structured metadata from large dataset files.
- Maintain processing status and execution manifests.
- Support local development through Docker Compose.
- Provide automated tests for important service behavior.

---

## Key Features

| Feature | Description |
|---|---|
| AI-assisted preparation | Uses an LLM to understand datasets and recommend relevant columns. |
| Dataset profiling | Examines dimensions, columns, data types, missing values, and statistical characteristics. |
| Intelligent column selection | Identifies useful analytical fields while preserving original records and values in the prepared dataset. |
| Natural-language assistance | Allows users to ask questions about dataset information and calculated KPIs. |
| Event-driven ETL | Processes prepared datasets asynchronously through RabbitMQ. |
| Bronze/Silver/Gold pipeline | Organizes ingestion, cleaning, validation, and analytical preparation. |
| Data quality management | Detects duplicates, missing values, malformed data, and invalid business values. |
| Descriptive BI | Provides KPIs, grouped aggregations, trends, and dataset reports. |
| Interactive dashboard | Provides a React-based interface for exploring results. |
| Authentication | Supports JWT-based access and refresh-token workflows. |
| Object storage | Stores original datasets, prepared data, processing outputs, and manifests. |

---

## System Architecture

DataMind follows a distributed, service-oriented architecture.

Each backend service has a specific responsibility and can be developed and executed independently.

### High-Level Architecture

```mermaid
flowchart TB
    U["User / Data Analyst"]
    FE["React + TypeScript Frontend"]

    AUTH["Auth Service"]
    AI["AI Assistant Service"]
    ETL["ETL Service"]
    BI["BI Service"]

    DB[("PostgreSQL")]
    MQ[["RabbitMQ"]]
    S3[("Silo / MinIO")]
    LLM["Ollama + LLM"]

    U --> FE

    FE --> AUTH
    FE --> AI
    FE --> ETL
    FE --> BI

    AUTH --> DB
    AI --> DB
    AI <--> LLM

    AI --> S3
    AI --> MQ

    MQ --> ETL
    ETL <--> S3
    ETL --> BI

    BI <--> S3
```

*Conceptual architecture showing the main services and infrastructure integrations.*

### Architectural Principles

**1. Service separation**

Authentication, AI-assisted preparation, ETL processing, and business intelligence are implemented as separate services.

**2. Synchronous communication**

REST APIs are used for direct requests, including frontend interactions and service operations that require an immediate response.

**3. Asynchronous communication**

RabbitMQ enables background processing without requiring the AI Assistant to wait for the complete ETL workflow.

**4. Separation of metadata and files**

PostgreSQL stores structured application information, while Silo stores datasets and processing artifacts.

**5. Independent development**

Each service has its own application structure, configuration, dependencies, and tests.

### Communication Model

| Communication | Technology | Purpose |
|---|---|---|
| Frontend → Backend | REST / HTTP | User requests and application operations |
| AI Assistant → Ollama | HTTP API | LLM inference |
| AI Assistant → RabbitMQ | AMQP | Publish prepared dataset events |
| RabbitMQ → ETL | AMQP | Deliver asynchronous processing jobs |
| Services → Silo | S3-compatible API | Read and write dataset objects |
| Services → PostgreSQL | SQLAlchemy / SQL | Persist structured information |

---

## End-to-End Workflow

The main DataMind workflow consists of several connected stages.

```mermaid
flowchart TD
    A["User uploads dataset"] --> B["Authentication"]
    B --> C["AI Assistant analyzes dataset"]
    C --> D["Dataset profiling"]
    D --> E["LLM-assisted column selection"]
    E --> F["KPI recommendations"]
    F --> G["Generate prepared CSV"]
    G --> H["Save prepared dataset to Silo"]
    H --> I["Publish dataset.prepared event"]
    I --> J["RabbitMQ"]
    J --> K["ETL consumes event"]
    K --> L["Bronze: Ingestion"]
    L --> M["Silver: Cleaning and validation"]
    M --> N["Gold: Analytical preparation"]
    N --> O["Save outputs and manifest"]
    O --> P["Register Gold dataset in BI"]
    P --> Q["Dashboard, KPIs and reports"]
```

### Workflow Explanation

1. **Dataset upload:** The user uploads a supported dataset through the frontend.
2. **AI analysis:** The AI Assistant profiles the dataset and interprets its structure.
3. **Preparation:** The system identifies relevant analytical columns and produces a prepared CSV.
4. **Object storage:** The prepared dataset is saved in Silo.
5. **Event publication:** The AI Assistant publishes a `dataset.prepared` event to RabbitMQ.
6. **ETL execution:** The ETL service consumes the event and retrieves the prepared CSV.
7. **Data transformation:** The ETL pipeline executes Bronze, Silver, and Gold processing stages.
8. **Manifest creation:** Processing status, outputs, quality information, and execution metadata are recorded.
9. **BI registration:** The Gold dataset is registered with the BI service.
10. **Analytics:** The frontend retrieves KPIs, aggregations, trends, and reports.

The ETL process runs asynchronously. The frontend can retrieve processing status without keeping the original upload request open until processing finishes.

---

## Microservices

### 1. Authentication Service

**Directory:** `auth-service/`

**Default port:** `8001`

Responsible for authentication and user account management.

Main capabilities:

- User registration.
- User login.
- JWT access-token generation.
- Refresh-token rotation.
- Logout and session revocation.
- Current-user information.
- Password recovery and reset workflows.

Security implementation includes Argon2 password hashing, HS256 JWT access tokens, and opaque refresh tokens stored as hashes in PostgreSQL.

Password recovery email delivery requires SMTP configuration.

### 2. AI Assistant Service

**Directory:** `ai-assistantservice/`

**Default port:** `8000`

Responsible for understanding and preparing uploaded datasets through AI-assisted workflows.

Main capabilities:

- Dataset upload and analysis.
- Support for CSV, XLSX, XLS, and JSON input formats.
- Dataset profiling and structural analysis.
- Column selection and relevance assessment.
- KPI recommendations.
- Prepared CSV generation.
- Natural-language conversations about datasets.
- Tool-assisted KPI and dataset queries.
- Publishing prepared dataset events to RabbitMQ.
- Persistence of dataset and conversation metadata.

#### AI and Orchestration

The AI Assistant uses:

- Ollama for local LLM inference.
- LangChain for tool integration.
- LangGraph for workflow orchestration.
- Pandas and NumPy for deterministic data analysis.

The LLM assists with understanding user intent, interpreting dataset characteristics, selecting relevant columns, and explaining results.

Actual calculations and data transformations are handled by Python-based tools and processing logic.

#### Main Analysis Workflow

```mermaid
flowchart TD
    A["Load Dataset"] --> B["Profile Dataset"]
    B --> C["Understand Dataset"]
    C --> D["Select Relevant Columns"]
    D --> E["Analyze KPI Requirements"]
    E --> F["Calculate KPIs"]
    F --> G["Export Prepared Dataset"]
    G --> H["Save to Silo"]
    H --> I["Publish Event"]
```

#### Dataset Conversations

The service provides tool-assisted conversations using dataset-specific context.

Available analytical tools include:

- Dataset overview.
- Dataset columns.
- KPI retrieval.
- Revenue by product.
- Top product by revenue.
- Revenue over time.
- Highest revenue day.

Conversation messages are persisted in PostgreSQL. User messages are tracked through pending, completed, and failed states to support reliable history management.

### 3. ETL Service

**Directory:** `etl-service/`

**Default port:** `8003`

Responsible for asynchronous dataset processing and data quality management.

Main capabilities:

- RabbitMQ event consumption.
- Dataset retrieval from Silo.
- Bronze/Silver/Gold transformations.
- Data type inference.
- Data validation and quality checks.
- Duplicate and malformed record detection.
- Quarantine of rejected records.
- Analytical dataset generation.
- Processing manifests and execution status.
- BI registration after successful processing.

The ETL service uses Pandas for data transformations and `aio-pika` for asynchronous RabbitMQ communication.

More information is provided in the [Data Processing Pipeline](#data-processing-pipeline) section.

### 4. Business Intelligence Service

**Directory:** `bi-service/`

**Default port:** `8002`

Responsible for descriptive analytics and exposing analytical results through APIs.

Main capabilities:

- Dataset registration.
- Dataset overview.
- KPI calculations.
- Grouped aggregations.
- Time-based trends.
- Analytical reports.
- Access to processed datasets in Silo.

Example KPIs include:

- Total revenue.
- Number of orders.
- Average order value.
- Revenue by product.
- Revenue over time.
- Other descriptive indicators defined by the dataset and requested analysis.

The BI service provides analytical APIs that the frontend uses to build dashboard visualizations.

### 5. Frontend Application

**Directory:** `frontend/`

**Default development port:** `5173`

The frontend provides the user interface for interacting with DataMind.

Built with React, TypeScript, and Vite, it connects to the backend APIs through HTTP requests.

Main responsibilities:

- Authentication and user interaction.
- Dataset uploads.
- AI-assisted analysis interface.
- Dataset and processing status views.
- ETL progress monitoring.
- Business intelligence dashboards.
- Analytical report and export interfaces.

---

## Data Processing Pipeline

DataMind organizes ETL processing into three major stages.

### Bronze Layer — Data Ingestion

The Bronze layer stores the prepared source dataset and ingestion-related artifacts.

Responsibilities:

- Preserve the prepared source CSV.
- Add ingestion metadata to an enriched dataset.
- Record source and processing information.
- Create initial metadata artifacts.

Typical outputs:

- Original prepared CSV.
- Enriched CSV.
- Ingestion metadata JSON.

### Silver Layer — Cleaning and Validation

The Silver layer improves data consistency and identifies quality problems.

Responsibilities:

- Normalize column names to snake_case.
- Infer data types.
- Detect missing and malformed values.
- Identify duplicate records.
- Validate required fields.
- Detect invalid conversions.
- Apply business validation rules.
- Separate rejected records into quarantine.

For e-commerce datasets, validation can include:

| Field | Validation |
|---|---|
| `unit_price` | Must not be negative |
| `quantity` | Must be greater than zero |
| `discount` | Must be between 0 and 1 |
| Required fields | Must be present and valid |

Typical outputs:

- Cleaned CSV.
- Data quality JSON.
- Quarantined rejected records.

### Gold Layer — Analytical Preparation

The Gold layer prepares cleaned data for downstream analytical operations.

For the supported e-commerce example, the pipeline calculates:

`line_total = unit_price × quantity × (1 - discount)`

It can then generate descriptive indicators such as:

- Total revenue.
- Number of distinct orders.
- Average order value.

Typical outputs:

- Processed analytical CSV.
- Dataset profile.
- KPI information.
- Execution manifest.

### Pipeline Execution and Reliability

The ETL service uses RabbitMQ queues and retry mechanisms to manage asynchronous processing.

The current messaging design includes:

| Queue / Exchange | Purpose |
|---|---|
| `datamind.events` | Topic exchange for application events |
| `datamind.etl.dataset-prepared` | Main ETL processing queue |
| `datamind.etl.dataset-prepared.retry` | Retry queue |
| `datamind.etl.dead` | Dead-letter exchange |
| `datamind.etl.dataset-prepared.dlq` | Dead-letter queue |

The prepared dataset event uses the routing key:

`dataset.prepared`

The current implementation uses persistent messages, publisher confirmations, mandatory routing, a default retry delay of 30 seconds, a maximum of three retries, and a consumer prefetch count of one.

**Delivery semantics:** RabbitMQ processing is designed around at-least-once delivery. It does not guarantee exactly-once execution. Consumers and downstream operations must account for possible duplicate delivery.

The ETL service records execution checkpoints in a manifest stored in Silo, allowing processing status and output information to remain available across container restarts.

---

## Data Storage and Messaging

### PostgreSQL

PostgreSQL stores structured application information.

Current application data includes:

- Users.
- Refresh sessions.
- Password reset tokens.
- Datasets.
- Conversations.
- Messages.
- Processing jobs table (introduced through database migration; not yet used as the active ETL execution registry).

The Auth and AI Assistant services use PostgreSQL for their application metadata and persistence requirements.

### Silo / MinIO

Silo provides S3-compatible object storage for dataset files and processing artifacts.

The configured bucket is:

`datamind-datasets`

Representative object key structure:

| Object key | Description |
|---|---|
| `original/{dataset_id}/original.{ext}` | Original uploaded dataset |
| `prepared/{dataset_id}/prepared_dataset.csv` | AI-prepared dataset |
| `bronze/{dataset_id}/raw/{file_name}` | Bronze source file |
| `bronze/{dataset_id}/enriched.csv` | Bronze enriched dataset |
| `bronze/{dataset_id}/metadata.json` | Bronze metadata |
| `silver/{dataset_id}/cleaned.csv` | Silver cleaned dataset |
| `silver/{dataset_id}/quality.json` | Silver quality report |
| `quarantine/{dataset_id}/rejected.csv` | Rejected records |
| `gold/{dataset_id}/processed_dataset.csv` | Gold analytical dataset |
| `etl/{dataset_id}/manifest.json` | ETL execution manifest |

The `dataset_id` is used to correlate dataset information across the AI Assistant, object storage, RabbitMQ events, ETL processing, and BI registration.

### RabbitMQ

RabbitMQ connects the AI Assistant and ETL service through asynchronous events.

This allows the dataset preparation operation to finish independently of the longer ETL workflow.

### Ollama

Ollama provides the LLM inference endpoint used by the AI Assistant.

The current configured model is:

`qwen3.5:4b`

Ollama is normally run separately from the root Docker Compose stack.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI and styling | Tailwind CSS |
| Routing and HTTP | React Router, Axios |
| Visualizations | Recharts |
| Backend framework | Python, FastAPI, Uvicorn |
| Data validation | Pydantic |
| AI inference | Ollama |
| AI orchestration | LangChain, LangGraph |
| Data processing | Pandas, NumPy |
| Relational database | PostgreSQL |
| Database integration | SQLAlchemy, Alembic |
| Messaging | RabbitMQ, aio-pika |
| Object storage | Silo / MinIO-compatible storage |
| Backend testing | pytest |
| Frontend testing | Vitest, Testing Library |
| Code quality | ESLint |
| Infrastructure | Docker, Docker Compose |

---

## Getting Started

### Prerequisites

Before running DataMind, install:

- Git.
- Node.js and npm.
- Python 3.12 for the ETL service.
- Docker and Docker Compose.
- A running PostgreSQL instance.
- RabbitMQ.
- Silo / MinIO-compatible object storage.
- Ollama and the configured model for AI functionality.

Other Python services may have their own compatible Python-version requirements.

### 1. Clone the Repository

```bash
git clone https://github.com/CLAY8l/DataMind.git
cd DataMind
```

### 2. Configure Environment Variables

Each component provides its own environment example.

Copy the examples for the services you intend to run:

```bash
cp frontend/.env.example frontend/.env
cp infrastructure/.env.example infrastructure/.env
cp ai-assistantservice/.env.example ai-assistantservice/.env
cp auth-service/.env.example auth-service/.env
cp bi-service/.env.example bi-service/.env
cp etl-service/.env.example etl-service/.env
```

On Windows PowerShell, use:

```powershell
Copy-Item frontend/.env.example frontend/.env
```

Repeat for the other components.

**Important configuration requirements:**

- Replace example secrets with securely generated values.
- Configure database URLs and credentials.
- Configure RabbitMQ connection details and runtime credentials.
- Configure Silo endpoints, bucket names, and application credentials.
- Configure the Ollama base URL and model.
- Configure the frontend API URLs.
- Never commit `.env` files or production credentials.

The root `.env.example` is a generic template. The individual service examples are the source of truth for service-specific settings.

### 3. Start Local Infrastructure

The included Docker Compose configuration starts the local infrastructure and selected services.

It does not start the AI Assistant, BI service, frontend, or Ollama.

Before starting the complete application, configure the required database roles, RabbitMQ identities, object-storage bucket, and service environment variables.

Refer to:

- [Infrastructure Guide](infrastructure/README.md)
- [PostgreSQL Provisioning Guide](infrastructure/postgres/README.md)

Start the Compose stack:

```bash
docker compose -f infrastructure/docker-compose.yml up --build
```

For host-run services, the included PostgreSQL mapping uses:

- Host: `localhost:5433`
- Container network: `postgres:5432`

### 4. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite development server normally starts at:

`http://localhost:5173`

Available scripts:

```bash
npm run dev
npm run build
npm run test
npm run test:watch
npm run lint
```

### 5. Start the AI Assistant

Configure its `.env` file and ensure Ollama, PostgreSQL, RabbitMQ, and Silo are accessible.

```bash
cd ai-assistantservice

python -m venv .venv
```

Activate the environment.

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the API:

```bash
python -m uvicorn app.main:app --reload --port 8000
```

### 6. Start the Auth Service

Follow the service-specific setup guide:

[Auth Service README](auth-service/README.md)

Install dependencies, configure PostgreSQL, and apply the required Alembic migrations before starting the service.

### 7. Start the BI Service

```bash
cd bi-service

python -m venv .venv
```

Activate the environment and install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the API:

```bash
python -m uvicorn app.main:app --reload --port 8002
```

### 8. Start the ETL Service

```bash
cd etl-service

python -m venv .venv
```

Activate the environment and install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Start the API:

```bash
python -m uvicorn app.main:app --reload --port 8003
```

Each backend service must be configured and run in its own terminal unless you use another deployment method.

---

## API Reference

Each FastAPI service provides interactive API documentation through Swagger UI at `/docs`.

### Default Service Endpoints

| Component | Port | Base URL |
|---|---:|---|
| AI Assistant | 8000 | `http://localhost:8000` |
| Auth | 8001 | `http://localhost:8001` |
| BI | 8002 | `http://localhost:8002` |
| ETL | 8003 | `http://localhost:8003` |
| Frontend | 5173 | `http://localhost:5173` |

### Important API Routes

| Service | Method | Endpoint | Purpose |
|---|---|---|---|
| AI Assistant | POST | `/api/v1/datasets/analyze` | Upload and analyze a dataset |
| Auth | POST | `/api/v1/auth/register` | Register a user |
| Auth | POST | `/api/v1/auth/login` | Authenticate a user |
| Auth | POST | `/api/v1/auth/refresh` | Refresh access credentials |
| Auth | POST | `/api/v1/auth/logout` | End a session |
| Auth | GET | `/api/v1/auth/me` | Retrieve current user |
| BI | POST | `/api/v1/datasets/register` | Register a processed dataset |
| BI | GET | `/api/v1/datasets/{dataset_id}/overview` | Retrieve dataset overview |
| BI | POST | `/api/v1/datasets/{dataset_id}/kpis` | Calculate KPIs |
| BI | POST | `/api/v1/datasets/{dataset_id}/aggregate` | Execute grouped aggregation |
| BI | POST | `/api/v1/datasets/{dataset_id}/trends` | Retrieve time-based trends |
| BI | GET | `/api/v1/datasets/{dataset_id}/report` | Generate analytical report |
| ETL | GET | `/health` | Check application health |
| ETL | GET | `/ready` | Check readiness |
| ETL | GET | `/api/v1/pipelines/{dataset_id}` | Retrieve ETL execution status |

The route list is representative. Consult the individual `/docs` pages for the complete request schemas, authentication requirements, and available operations.

### Example: Register a Dataset with BI

A CSV must already exist in Silo before it can be registered.

```bash
curl -X POST http://localhost:8002/api/v1/datasets/register \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "sales-2026",
    "storage": {
      "provider": "minio",
      "bucket": "datamind-datasets",
      "object_key": "processed/sales-2026/processed_dataset.csv"
    },
    "metadata": {
      "source": "example"
    }
  }'
```

### Example: Retrieve a Dataset Overview

```bash
curl http://localhost:8002/api/v1/datasets/sales-2026/overview
```

### Example: Calculate KPIs

```bash
curl -X POST http://localhost:8002/api/v1/datasets/sales-2026/kpis \
  -H "Content-Type: application/json" \
  -d '{
    "definitions": [
      {
        "name": "total_revenue",
        "operation": "sum",
        "column": "revenue"
      },
      {
        "name": "order_count",
        "operation": "count"
      }
    ]
  }'
```

The example assumes that the registered dataset contains a `revenue` column.

---

## Project Structure

```text
DataMind/
│
├── ai-assistantservice/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   ├── tools/
│   │   ├── storage/
│   │   ├── messaging/
│   │   └── ...
│   ├── scripts/
│   ├── tests/
│   └── requirements.txt
│
├── auth-service/
│   ├── app/
│   ├── migrations/
│   ├── tests/
│   └── README.md
│
├── bi-service/
│   ├── app/
│   ├── docs/
│   ├── tests/
│   └── requirements.txt
│
├── etl-service/
│   ├── app/
│   │   ├── api/
│   │   ├── pipeline/
│   │   ├── messaging/
│   │   ├── storage/
│   │   └── ...
│   ├── tests/
│   └── requirements-dev.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── contexts/
│   │   ├── services/
│   │   └── ...
│   └── package.json
│
├── infrastructure/
│   ├── docker-compose.yml
│   ├── postgres/
│   └── README.md
│
├── docs/
│
├── CONTRIBUTING.md
└── README.md
```

*The structure above summarizes the main project directories; individual internal folders may evolve as development continues.*

---

## Testing and Quality Assurance

DataMind includes automated tests across its frontend and backend services.

### Reported Test Results

The following results reflect the test runs reported during development. They should not be interpreted as a fully passing end-to-end test suite.

| Component | Reported result | Status |
|---|---:|---|
| Frontend | 20 passed | Passed |
| BI Service | 18 passed | Passed |
| AI Assistant | 106 passed, 2 failed | Partial |
| ETL Service | 45 passed, 1 failed | Partial |
| Auth Service | Test collection blocked by missing dependencies | Pending |

### Known Test Issues

- AI Assistant: two configuration-related tests failed in the full suite, although they passed when run individually.
- ETL: a missing-object test exposed a mismatch between the fake storage error code and the error codes handled by the implementation.
- Auth: test collection was blocked by missing `jwt` and `alembic` dependencies in the test environment.

These issues should be resolved and the complete test suite rerun before declaring the application fully validated.

### Running Tests

Frontend:

```bash
cd frontend
npm run test
```

Python services:

```bash
python -m pytest
```

For service-specific test instructions, consult each service's configuration and requirements files.

---

## Security

Security is implemented at the service level.

Current measures include:

- Password hashing with Argon2.
- JWT access tokens signed with HS256.
- Rotating opaque refresh tokens.
- Refresh-token hashes stored in PostgreSQL.
- Authenticated dataset and conversation operations in the AI Assistant.
- Dataset ownership verification in ETL status access.
- Environment-based secret configuration.
- Separate runtime credentials for infrastructure services.
- CORS configuration for frontend access.

### Current Security Considerations

The BI API does not yet implement user or tenant authorization. Access control should be extended consistently across all services before production deployment.

Infrastructure bootstrap credentials should not be reused as application credentials.

---

## Current Limitations

DataMind is an active development project. Some architectural and operational improvements remain necessary.

| Area | Current limitation |
|---|---|
| Deployment | Root Compose does not start every application component. |
| BI security | BI endpoints do not yet provide user/tenant authorization. |
| BI persistence | The dataset registry currently uses local JSON storage. |
| Dataset discovery | A centralized backend dataset-listing API is not available. |
| Conversation discovery | A centralized backend conversation-listing API is not available. |
| ETL coordination | Execution locks are process-local and need distributed coordination for horizontal scaling. |
| Messaging | Delivery is at-least-once, not exactly-once. |
| Recovery | A centralized outbox and reconciliation mechanism is not implemented. |
| Observability | Monitoring and distributed tracing are not yet integrated. |
| AI evaluation | A formal LLM evaluation dataset and benchmark are not yet available. |
| Performance | Comprehensive load and performance benchmarks are not yet available. |
| Testing | Some service tests still require fixes or environment configuration. |

These limitations define important areas for future development rather than indicating that the overall architecture is unsuitable.

---

## Roadmap

Potential future improvements include:

### Architecture and Infrastructure

- [ ] Containerize and orchestrate all application components.
- [ ] Improve distributed ETL execution coordination.
- [ ] Introduce reliable event reconciliation and outbox patterns.
- [ ] Improve horizontal scalability.

### Data Management

- [ ] Implement centralized dataset listing and discovery APIs.
- [ ] Improve BI registry persistence.
- [ ] Introduce richer dataset lineage and processing history.
- [ ] Expand data quality rules and validation capabilities.

### Security

- [ ] Introduce consistent authorization across all backend services.
- [ ] Add BI user and tenant access control.
- [ ] Improve service-to-service authentication.

### Observability and Testing

- [ ] Integrate Prometheus and Grafana.
- [ ] Add distributed tracing and structured logging.
- [ ] Add performance and load testing.
- [ ] Resolve remaining automated test failures.
- [ ] Develop a formal LLM evaluation process.

### User Experience

- [ ] Add a centralized dataset management interface.
- [ ] Improve ETL progress and failure visualization.
- [ ] Expand dashboard customization.
- [ ] Add more export and reporting capabilities.

---

## Contributing

Contributions are welcome.

Before contributing, read [CONTRIBUTING.md](CONTRIBUTING.md).

Recommended development workflow:

1. Create a task-specific branch.
2. Implement the change.
3. Add or update relevant tests.
4. Verify the affected service.
5. Commit using the project's commit conventions.
6. Open a pull request against `main`.

Suggested branch prefixes:

- `feature/`
- `fix/`
- `docs/`
- `refactor/`
- `test/`
- `setup/`

Use the commit convention:

```text
type: short description
```

Examples:

```text
feat: implement dataset profiling
fix: handle missing Silo objects
docs: update architecture documentation
test: add ETL retry tests
```

Do not commit secrets, local environment files, generated datasets, or temporary development artifacts.

---

## License

No declared open-source license is currently included in this repository.

Until a license is selected and added, all rights remain with the copyright holder. The project should not be treated as freely redistributable.

---

## Contact and Acknowledgements

**Maintainer:** [@CLAY8l](https://github.com/CLAY8l)

**Repository:** [CLAY8l/DataMind](https://github.com/CLAY8l/DataMind)

**Issues and bug reports:** [GitHub Issues](https://github.com/CLAY8l/DataMind/issues)

**Acknowledgements:** To be completed with the project contributors, academic supervisors, and any external datasets or resources used.

---

<div align="center">

**DataMind — Turning raw data into meaningful insights.**

Built with Python, React, PostgreSQL, RabbitMQ, and AI-assisted workflows.

</div>
