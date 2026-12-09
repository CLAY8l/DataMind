-- Operator-managed table ownership and runtime grants.
-- Run manually after the Auth migrations have created every required table.
-- Review infrastructure/postgres/README.md and current ownership before use.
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
DECLARE
    object_name text;
    object_owner text;
    runtime_role record;
BEGIN
    IF current_database() <> current_setting('datamind.provisioning_database') THEN
        RAISE EXCEPTION
            'Connect to the configured POSTGRES_DB before granting privileges.';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'datamind_auth_runtime')
       OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'datamind_auth_migrator')
       OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'datamind_ai_runtime') THEN
        RAISE EXCEPTION
            'Run and review least-privilege-roles.sql before granting table privileges.';
    END IF;

    FOR runtime_role IN
        SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolreplication,
               rolbypassrls, rolcanlogin, rolinherit
        FROM pg_roles
        WHERE rolname IN (
            'datamind_auth_runtime',
            'datamind_auth_migrator',
            'datamind_ai_runtime'
        )
    LOOP
        IF runtime_role.rolsuper
           OR runtime_role.rolcreatedb
           OR runtime_role.rolcreaterole
           OR runtime_role.rolreplication
           OR runtime_role.rolbypassrls
           OR NOT runtime_role.rolcanlogin
           OR runtime_role.rolinherit THEN
            RAISE EXCEPTION
                'Role % has unexpected privileges or attributes; review it manually.',
                runtime_role.rolname;
        END IF;
    END LOOP;

    IF EXISTS (
        SELECT 1
        FROM pg_auth_members
        WHERE member IN (
            SELECT oid
            FROM pg_roles
            WHERE rolname IN (
                'datamind_auth_runtime',
                'datamind_auth_migrator',
                'datamind_ai_runtime'
            )
        )
    ) THEN
        RAISE EXCEPTION
            'A runtime or migration role has role memberships; inspect them before proceeding.';
    END IF;

    FOREACH object_name IN ARRAY ARRAY[
        'users',
        'refresh_sessions',
        'password_reset_tokens',
        'datasets',
        'conversations',
        'messages',
        'processing_jobs'
    ]
    LOOP
        SELECT tableowner
        INTO object_owner
        FROM pg_tables
        WHERE schemaname = 'public'
          AND tablename = object_name;

        IF object_owner IS NULL THEN
            RAISE EXCEPTION
                'Expected public.% to exist; apply and verify the Auth migration chain first.',
                object_name;
        END IF;

        IF object_owner NOT IN ('datamind', 'datamind_auth_migrator') THEN
            RAISE EXCEPTION
                'public.% is owned by %, not an approved bootstrap or migration owner. Review ownership manually.',
                object_name,
                object_owner;
        END IF;
    END LOOP;

    SELECT tableowner
    INTO object_owner
    FROM pg_tables
    WHERE schemaname = 'public'
      AND tablename = 'alembic_version';

    IF object_owner IS NOT NULL
       AND object_owner NOT IN ('datamind', 'datamind_auth_migrator') THEN
        RAISE EXCEPTION
            'public.alembic_version is owned by %, not an approved bootstrap or migration owner. Review ownership manually.',
            object_owner;
    END IF;
END
$$;

ALTER TABLE public.users OWNER TO datamind_auth_migrator;
ALTER TABLE public.refresh_sessions OWNER TO datamind_auth_migrator;
ALTER TABLE public.password_reset_tokens OWNER TO datamind_auth_migrator;
ALTER TABLE public.datasets OWNER TO datamind_auth_migrator;
ALTER TABLE public.conversations OWNER TO datamind_auth_migrator;
ALTER TABLE public.messages OWNER TO datamind_auth_migrator;
ALTER TABLE public.processing_jobs OWNER TO datamind_auth_migrator;
ALTER TABLE IF EXISTS public.alembic_version OWNER TO datamind_auth_migrator;

REVOKE ALL ON TABLE
    public.users,
    public.refresh_sessions,
    public.password_reset_tokens,
    public.datasets,
    public.conversations,
    public.messages,
    public.processing_jobs
FROM PUBLIC;

GRANT SELECT, INSERT, UPDATE ON TABLE
    public.users,
    public.refresh_sessions,
    public.password_reset_tokens
TO datamind_auth_runtime;

GRANT SELECT, INSERT, UPDATE ON TABLE
    public.datasets,
    public.conversations,
    public.messages
TO datamind_ai_runtime;

COMMIT;
