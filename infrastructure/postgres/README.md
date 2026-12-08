# PostgreSQL runtime and migration roles

The Compose `POSTGRES_USER` is the PostgreSQL bootstrap superuser. Use it only
to initialize PostgreSQL and perform reviewed administrative provisioning.
Neither API service receives that credential. The SQL files here are operator
runbooks: no application startup path executes them.

The existing shared database is named `DataMind`. Keep that spelling in
`POSTGRES_DB` and both service DSNs. These scripts do not create or rename a
database; they use the configured name supplied by the operator.

## Provisioning procedure

1. Back up the database and verify the target database, current migration
   revision, table owners, existing role memberships, grants, and any consumers
   outside this repository. Do not assume the current owner is `datamind`.
   `least-privilege-roles.sql` revokes `CREATE` on `public` from `PUBLIC`; stop
   and review if any other application relies on that broad privilege.
2. Review and manually run `least-privilege-roles.sql` as the bootstrap
   administrator, connected to the exact `POSTGRES_DB` value. It aborts if the database is
   wrong or any target role already exists. It creates non-superuser roles,
   applies only database/schema access, and does not change table ownership.
   From the repository root, run it with
   `psql -v ON_ERROR_STOP=1 -v database_name="$env:POSTGRES_DB" -d "$env:POSTGRES_DB" -f infrastructure/postgres/least-privilege-roles.sql`.
   Set `$env:POSTGRES_DB` to the same value as `infrastructure/.env` (currently
   `DataMind`) without changing its case.
3. Set each role password interactively using `\password
   datamind_auth_runtime`, `\password datamind_auth_migrator`, and
   `\password datamind_ai_runtime`. Store resulting credentials in the
   deployment secret store; never put password literals in these scripts.
4. For a new database, run the Auth migration chain with `POSTGRES_DB` and
   `MIGRATION_DATABASE_URL` set in the operator process. The migration URL must
   use the migrator role and the same exact database name. For an existing database,
   inspect ownership and review `least-privilege-grants.sql` before proceeding.
5. After all expected tables exist, manually run
   `least-privilege-grants.sql` as the bootstrap administrator. It aborts if
   expected tables or roles are missing, if role attributes/memberships are
   unexpected, or if any table owner is not `datamind` or
   `datamind_auth_migrator`. It transfers only the enumerated existing tables
   from the known bootstrap owner to the migration role and then applies
   runtime grants. If the owner is different, stop and resolve ownership
   manually; do not weaken the preflight or transfer ownership blindly.
   From the repository root, run it with
   `psql -v ON_ERROR_STOP=1 -v database_name="$env:POSTGRES_DB" -d "$env:POSTGRES_DB" -f infrastructure/postgres/least-privilege-grants.sql`.
6. Update runtime DSNs and restart services through the normal deployment
   process. Do not pass bootstrap or migration credentials to either API
   runtime.

The migration role owns the Auth and metadata tables and has `CREATE` on
`public`; it is not a superuser. This ownership is required for Alembic to alter
existing tables. New tables created by Alembic are already owned by the
migration role. The preflight accepts only the known bootstrap or migration
owner for the enumerated tables and `alembic_version` if present.

The AI role has only `CONNECT`, schema `USAGE`, and `SELECT`, `INSERT`, `UPDATE`
on `datasets`, `conversations`, and `messages`. It receives no privileges on
Auth tables, `processing_jobs`, sequences, or DDL. There are no sequences in
the current schema. Auth runtime gets `SELECT`, `INSERT`, and `UPDATE` on its
three Auth tables; current Auth code does not delete rows.

`REVOKE CREATE ON SCHEMA public FROM PUBLIC` can affect software not represented
in this repository. Confirm that no other application depends on creating
objects in `public` before execution. Future migrations that add tables must
explicitly update the reviewed grant script; do not grant broad default table
privileges across the shared schema.

## Migration and runtime DSNs

- Auth API runtime uses `DATABASE_URL` with `datamind_auth_runtime`.
- Auth Alembic commands require `MIGRATION_DATABASE_URL` with
  `datamind_auth_migrator`; the variable is consumed only by the explicit
  migration process.
- AI runtime uses `DATABASE_URL` with `datamind_ai_runtime`.
- Compose passes only Auth runtime `DATABASE_URL` to the Auth API. The AI
  Assistant is not added to Compose; configure its runtime DSN in its own
  deployment environment.

Use URL-safe generated passwords or percent-encode reserved characters in DSNs.
The Compose runtime DSN and both service `.env.example` DSNs use the same
`POSTGRES_DB` value; for the existing database this is `DataMind`.
The SQL scripts pass the name as a psql-quoted literal for comparison and as a
psql-quoted identifier for `GRANT CONNECT`, preserving case and preventing
identifier injection. No database name is interpolated into dynamic SQL.
For production, use TLS for PostgreSQL and keep credentials in a secret manager
or a supported file-secret mechanism. Docker users with inspection access can
read environment-injected credentials.

## Verification, rotation, and revocation

After manual provisioning, inspect `pg_roles`, `pg_auth_members`,
`information_schema.role_table_grants`, and `pg_tables` to verify attributes,
memberships, grants, and ownership. In a disposable PostgreSQL database, verify
that AI runtime can perform its required DML but cannot access Auth tables,
delete rows, create objects, or run DDL. Do not perform these checks against
production by mutating data.

Rotate passwords with `\password role_name`, update the corresponding deployment
secret, roll services through the normal deployment process, and revoke the old
credential. For an incident, use `ALTER ROLE role_name NOLOGIN` and revoke
database/table grants as approved; inspect active sessions and dependencies
before dropping a role. Do not drop roles or change ownership as routine
rotation.
