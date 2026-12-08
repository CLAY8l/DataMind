-- Operator-managed role setup. Review infrastructure/postgres/README.md.
-- Run manually as the bootstrap administrator. This file contains no passwords
-- and does not change table ownership or grant application table privileges.
\if :{?database_name}
\else
\echo 'Pass -v database_name=<POSTGRES_DB> and connect to that database.'
\quit 3
\endif

SELECT set_config(
    'datamind.provisioning_database',
    :'database_name',
    false
);

BEGIN;

DO $$
BEGIN
    IF current_database() <> current_setting('datamind.provisioning_database') THEN
        RAISE EXCEPTION
            'Connect to the configured POSTGRES_DB before provisioning roles.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname IN (
            'datamind_auth_runtime',
            'datamind_auth_migrator',
            'datamind_ai_runtime'
        )
    ) THEN
        RAISE EXCEPTION
            'A target role already exists. Inspect its attributes and grants before proceeding.';
    END IF;
END
$$;

CREATE ROLE datamind_auth_runtime
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT;
CREATE ROLE datamind_auth_migrator
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT;
CREATE ROLE datamind_ai_runtime
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT;

GRANT CONNECT ON DATABASE :"database_name"
    TO datamind_auth_runtime, datamind_auth_migrator, datamind_ai_runtime;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public
    TO datamind_auth_runtime, datamind_auth_migrator, datamind_ai_runtime;
GRANT CREATE ON SCHEMA public TO datamind_auth_migrator;

COMMIT;
