# DataMind Auth Service

The Auth Service owns user accounts and authentication data in PostgreSQL. It
uses Argon2id password hashes, short-lived JWT access tokens, and opaque,
rotating refresh tokens stored as SHA-256 hashes. Refresh tokens are only
returned in an HttpOnly cookie; access tokens are held in frontend memory.

## Run locally

From `auth-service`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` to a PostgreSQL database and replace `JWT_SECRET` with a
cryptographically random value of at least 32 characters. For example, generate
one with Python:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Apply migrations and start the API:

```powershell
alembic upgrade head
python -m uvicorn app.main:app --reload --port 8001
```

The same Alembic history also manages DataMind metadata tables. See
`docs/database-architecture.md` for table ownership, relationships, and the
database inspection and migration workflow.

The root `infrastructure/docker-compose.yml` includes PostgreSQL and the auth
container. Copy `infrastructure/.env.example` to `infrastructure/.env`, replace
the database password and JWT secret, and run `docker compose up --build`.
Password recovery requires SMTP settings; without SMTP, the endpoint responds
with `503` rather than claiming that a reset email was sent.

## API

The service is mounted at `/api/v1/auth`; interactive API documentation is
available at `/docs`.

| Method and path | Purpose |
| --- | --- |
| `POST /register` | Create an account and issue access/refresh tokens |
| `POST /login` | Verify email/password and issue tokens |
| `POST /refresh` | Rotate the HttpOnly refresh cookie and issue a new access token |
| `POST /logout` | Revoke the current refresh session and clear its cookie |
| `GET /me` | Return the authenticated user's profile (`Authorization: Bearer ...`) |
| `POST /forgot-password` | Email a one-time reset link; requires SMTP |
| `POST /reset-password` | Consume a one-time reset token and revoke all refresh sessions |

Registration and password reset require a 12–128 character password containing
at least one letter and one number. The frontend and auth service must be served
from the same site so the `SameSite=Lax` refresh cookie is sent; production
deployments must set `REFRESH_COOKIE_SECURE=true` and use HTTPS.

## Tests

From `auth-service`:

```powershell
python -m pytest
python -m pytest tests\test_auth_api.py
```

The API tests use an isolated in-memory SQLite database. Production data is
stored in PostgreSQL and schema changes are managed with Alembic.
