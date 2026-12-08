# DataMind

DataMind is a multi-service business intelligence platform. The repository
contains the AI Assistant (`ai-assistantservice`), the Silo-backed BI API
(`bi-service`), a local CSV ETL pipeline (`etl-service`), and the RabbitMQ/Silo
infrastructure (`infrastructure`).

## Web application

The React/TypeScript frontend is in `frontend`. It calls the existing
AI Assistant, BI Service, and the standalone PostgreSQL-backed
`auth-service`; the browser never connects directly to PostgreSQL, RabbitMQ,
or Silo.

```powershell
Set-Location frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Configure the three `VITE_*_API_URL` values in `frontend/.env` for the
corresponding FastAPI services. API calls are made only to implemented routes.
Dataset and conversation listing APIs are not currently available: datasets
successfully registered from this browser are stored as per-user metadata in
local storage, while conversations can only be resumed by their stored ID.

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