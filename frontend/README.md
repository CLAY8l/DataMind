# DataMind Frontend

Responsive React + TypeScript dashboard for the DataMind microservices. It uses
Vite, Tailwind CSS, reusable shadcn-style primitives, React Router, Axios,
Recharts, and Lucide icons.

## Run locally

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Set these service URLs in `.env`:

| Variable | Default | Service |
| --- | --- | --- |
| `VITE_AI_ASSISTANT_API_URL` | `http://localhost:8000` | AI Assistant |
| `VITE_BI_API_URL` | `http://localhost:8002` | BI Service |
| `VITE_AUTH_API_URL` | `http://localhost:8001` | Auth Service |
| `VITE_ETL_API_URL` | `http://localhost:8003` | ETL Service |

Start PostgreSQL and Auth Service with `docker compose up --build` from
`infrastructure` after configuring `infrastructure/.env` from its example.
Run the analytics APIs separately so they do not conflict on port 8000:

```powershell
# From ai-assistantservice
python -m uvicorn app.main:app --reload --port 8000

# From bi-service
python -m uvicorn app.main:app --reload --port 8002
```

The existing Compose file does not start either analytics API.

## Checks

Run from `frontend`:

```powershell
npm run build
npm test
npm run lint
```

## API integration and current backend limits

- Dataset uploads call `POST /api/v1/datasets/analyze` on the AI Assistant,
  then register the returned Silo CSV using the BI Service's
  `POST /api/v1/datasets/register`.
- Dataset details use the existing AI dataset lookup and BI overview routes.
- Dataset execution status is requested from
  `GET /api/v1/pipelines/{dataset_id}` through the ETL service. The current
  ETL API exposes health/readiness only, so execution status remains explicitly
  unavailable until that service adds the manifest-backed route.
- The Assistant creates, sends messages to, and retrieves individual
  conversations using the existing conversation API.
- BI reports, KPIs, category summaries, and trends use the existing BI API.
  Date-range controls filter the real trend periods returned to the browser;
  the BI API does not currently accept a server-side date-range filter.
- Neither analytics backend currently provides dataset or conversation
  listing. The frontend stores only successfully registered dataset metadata
  and the current conversation ID in user-scoped browser local storage. This
  is not a cross-device dataset registry.
- The BI and AI APIs do not currently authenticate requests or enforce
  per-user dataset ownership. The Auth Service protects frontend routes but
  does not add authorization to those existing services.
- Password reset requires valid SMTP configuration. Without it, the Auth
  Service reports recovery as unavailable.

No sample KPI, trend, or dataset values are used to fill unavailable API data.
