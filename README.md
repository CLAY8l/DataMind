# DataMind

DataMind is a multi-service business intelligence platform. The repository
contains the AI Assistant (`ai-assistantservice`), the Silo-backed BI API
(`bi-service`), a local CSV ETL pipeline (`etl-service`), and the RabbitMQ/Silo
infrastructure (`infrastructure`).

## Web application

The React/TypeScript frontend is in `frontend`. It calls the AI Assistant,
BI Service, ETL Service, and the standalone PostgreSQL-backed `auth-service`;
the browser never connects directly to PostgreSQL, RabbitMQ, or Silo.

```powershell
Set-Location frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Configure the `VITE_*_API_URL` values in `frontend/.env` for the corresponding
FastAPI services, including `VITE_ETL_API_URL` (default
`http://localhost:8003`). Dataset and conversation listing APIs are not
currently available: dataset IDs and display metadata are stored per user in
browser local storage, and conversations can only be resumed by their stored
ID. The frontend saves a dataset after AI preparation returns, before BI
registration completes, so a BI registration error does not discard awareness
of a dataset already published for ETL processing.

The ETL page reconciles saved dataset IDs with
`GET /api/v1/pipelines/{dataset_id}` and displays backend-reported execution
status, stage checkpoints, counts, and errors when returned. The current ETL
API exposes health/readiness endpoints only; it does not yet expose manifest
listing or execution-detail routes. Until those HTTP routes are added, ETL
status is shown as unavailable rather than inferred from service health.

## Authentication

The repository does not previously include an authentication API. The new
`auth-service` uses PostgreSQL, Argon2id password hashing, JWT access tokens,
and rotating HttpOnly refresh cookies. See [auth-service/README.md](auth-service/README.md)
for setup and endpoint details. The BI Service currently has no user/tenant
authorization; authentication protects the frontend and auth API but does not
add ownership checks to the existing AI/BI services.

## Service documentation

- [BI Service](bi-service/README.md)
- [BI integration contract](bi-service/docs/integration-contract.md)
- [Auth Service](auth-service/README.md)