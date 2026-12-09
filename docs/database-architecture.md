# DataMind metadata database

DataMind uses the existing PostgreSQL database for structured metadata. Dataset
contents remain in Silo; PostgreSQL stores only ownership, lifecycle, and object
location metadata. The existing Auth Service Alembic history is the sole
authoritative migration history for this database. Database migrations are
applied once as a deployment operation, not independently by each service.
The existing database name is `DataMind`; Compose, Auth, AI, and operator
provisioning must preserve that exact case.

## Tables and ownership

| Table | Responsibility | Service owner |
| --- | --- | --- |
| `users` | User identity and password hashes | Auth Service |
| `refresh_sessions` | Hashed refresh-token sessions | Auth Service |
| `password_reset_tokens` | Hashed, one-time password-reset tokens | Auth Service |
| `datasets` | Dataset metadata, owner, storage object keys, upload and analysis states, and JSONB analysis result | AI Assistant |
| `conversations` | User- and dataset-associated conversations | AI Assistant |
| `messages` | Conversation messages and response status | AI Assistant |
| `processing_jobs` | Reserved processing state per dataset | No ETL/BI runtime consumer is implemented in this repository |

Auth and metadata tables remain in the existing `public` schema. Auth owns the
Alembic history; Auth runtime and AI runtime use separate non-superuser roles,
and Alembic uses a separate migration role. The AI runtime role needs
`SELECT`, `INSERT`, and `UPDATE` only on `datasets`, `conversations`, and
`messages`; it must not access Auth tables or `processing_jobs`. It does not
need `DELETE` or sequence privileges. See
`infrastructure/postgres/README.md` for manual provisioning and ownership
preflight. Table and repository ownership remain the service boundaries.

`conversations` includes both a user foreign key and a composite foreign key to
`datasets(user_id, id)`, so the database rejects a conversation that associates
one user with another user's dataset. Foreign keys use restrictive deletion
behavior to prevent accidental loss of owned metadata or history. Status checks
constrain message, dataset, and processing-job lifecycle values. Processing-job
status changes require an explicit service update; publishing an event does not
complete a job.

## Entity relationship diagram

```mermaid
erDiagram
    users ||--o{ datasets : owns
    users ||--o{ conversations : owns
    datasets ||--o{ conversations : contains
    conversations ||--o{ messages : contains
    datasets ||--o{ processing_jobs : tracks

    users {
        uuid id PK
        string full_name
        string email
        string password_hash
        timestamptz created_at
    }
    datasets {
        uuid id PK
        uuid user_id FK
        string name
        string file_format
        bigint file_size
        bigint row_count
        integer column_count
        string storage_provider
        string storage_bucket
        string original_object_key
        string prepared_object_key
        string processed_object_key
        jsonb analysis_result
        string upload_status
        string analysis_status
        timestamptz created_at
        timestamptz updated_at
    }
    conversations {
        uuid id PK
        uuid user_id FK
        uuid dataset_id FK
        string title
        timestamptz created_at
        timestamptz updated_at
    }
    messages {
        uuid id PK
        uuid conversation_id FK
        string role
        text content
        string status
        timestamptz created_at
    }
    processing_jobs {
        uuid id PK
        uuid dataset_id FK
        string service_name
        string status
        text error_message
        timestamptz started_at
        timestamptz completed_at
        timestamptz created_at
        timestamptz updated_at
    }
```

## Storage and service boundaries

- Original, AI-prepared, and ETL-processed file contents belong in Silo objects,
  not PostgreSQL.
- `datasets.analysis_result` stores the complete structured analysis output as
  PostgreSQL JSONB, including profiling, understanding, selected columns, and
  KPI recommendations/results. It contains analysis metadata only—not CSV
  contents, rows, or other original dataset records.
- Original and prepared dataset files remain in Silo; PostgreSQL stores their
  object keys and metadata.
- Dataset metadata records the Silo provider, bucket, and object keys. Credentials
  remain in backend environment configuration and are never stored in table
  records or sent to the frontend.
- Auth remains the authority for user records and authentication. The AI
  Assistant owns dataset/conversation/message persistence; ETL and BI own
  processing-job updates for their respective service names.
- The AI Assistant's production dataset, conversation, and message persistence
  uses PostgreSQL and authenticated owner-scoped repositories. Legacy JSON
  registry modules remain available for their direct unit tests; production
  API paths do not import legacy JSON records or fall back to JSON persistence.
- The AI Assistant verifies bearer tokens through Auth Service and scopes every
  dataset and conversation operation to the authenticated user. Message access
  is scoped through the owning conversation.

## Migrations and Docker PostgreSQL

From `auth-service`, configure the Auth runtime `DATABASE_URL` and `JWT_SECRET`
for the API. Provide `MIGRATION_DATABASE_URL` only to the operator's Alembic
process, then inspect and apply the existing chain:

```powershell
alembic current
alembic upgrade head
alembic current
```

The Auth container starts the API only; it does not run Alembic automatically.
In Compose, run migrations as an explicit one-off operator process with
`MIGRATION_DATABASE_URL`; Compose does not pass that credential to the Auth API
container. See `auth-service/README.md` for the command.

The metadata revisions follow `0001_create_auth_tables`; revision
`0003_add_dataset_analysis_result` adds the nullable JSONB column to `datasets`.
Its downgrade removes only that column. Do not run downgrades against a
development or production database. Upgrade/downgrade verification belongs on
an isolated test database.

In the Compose network, services connect to PostgreSQL at `postgres:5432`. From
the host, the published port is `localhost:5432`. To connect interactively
without putting a database password in the command line:

```powershell
docker exec -it datamind-postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

In `psql`, inspect relations and definitions with:

```sql
\dt
\d public.datasets
\d public.conversations
\d public.messages
\d public.processing_jobs
```

Apply migrations only after confirming the target database and its current
revision. The migration does not drop or recreate existing auth tables.
