from pathlib import Path
import re


def test_ai_runtime_provisioning_grants_only_required_table_dml():
    sql_directory = (
        Path(__file__).resolve().parents[2]
        / "infrastructure"
        / "postgres"
    )
    roles_sql = (sql_directory / "least-privilege-roles.sql").read_text(
        encoding="utf-8"
    ).lower()
    grants_sql = (sql_directory / "least-privilege-grants.sql").read_text(
        encoding="utf-8"
    ).lower()

    assert (
        "create role datamind_ai_runtime\n"
        "    login nosuperuser nocreatedb nocreaterole noreplication nobypassrls noinherit;"
    ) in roles_sql
    grant = re.search(
        r"grant select, insert, update on table\s+([^;]+?)\s+to datamind_ai_runtime;",
        grants_sql,
        re.DOTALL,
    )
    assert grant is not None
    assert [table.strip() for table in grant.group(1).split(",")] == [
        "public.datasets",
        "public.conversations",
        "public.messages",
    ]
    assert "grant delete" not in grants_sql
    assert "grant usage, select on all sequences" not in grants_sql
    assert "grant create on schema public to datamind_ai_runtime" not in roles_sql
