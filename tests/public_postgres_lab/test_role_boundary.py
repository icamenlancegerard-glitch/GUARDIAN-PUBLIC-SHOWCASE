"""Standalone demonstration of a narrow PostgreSQL SECURITY DEFINER boundary.

This is an educational toy schema, not Guardian's private schema or roles.
The application login can execute one guarded function but cannot directly
read or update the backing permit table.
"""
from __future__ import annotations

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

import psycopg


SCHEMA = "guardian_role_lab"
TABLE = f"{SCHEMA}.permits"
FUNCTION = f"{SCHEMA}.consume_permit(uuid,text,text,text)"


def _admin_dsn() -> str:
    value = os.environ.get("PG_DSN")
    if not value:
        raise RuntimeError("PG_DSN must point to the disposable PostgreSQL lab")
    return value


def _app_dsn() -> str:
    value = os.environ.get("PG_APP_DSN")
    if not value:
        raise RuntimeError("PG_APP_DSN must point to the disposable app-role login")
    return value


class PublicPostgresRoleBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This lab intentionally provisions dedicated roles and a schema.
        # Use only the disposable database created by the CI workflow.
        with psycopg.connect(_admin_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA IF EXISTS guardian_role_lab CASCADE")
                cur.execute("DROP ROLE IF EXISTS guardian_lab_app")
                cur.execute("DROP ROLE IF EXISTS guardian_lab_fn_owner")
                cur.execute("DROP ROLE IF EXISTS guardian_lab_table_owner")
                cur.execute(
                    "CREATE ROLE guardian_lab_table_owner NOLOGIN NOSUPERUSER NOBYPASSRLS"
                )
                cur.execute(
                    "CREATE ROLE guardian_lab_fn_owner NOLOGIN NOSUPERUSER NOBYPASSRLS"
                )
                cur.execute(
                    "CREATE ROLE guardian_lab_app LOGIN NOSUPERUSER NOBYPASSRLS "
                    "PASSWORD 'disposable-app-only'"
                )
                cur.execute(
                    "CREATE SCHEMA guardian_role_lab AUTHORIZATION guardian_lab_table_owner"
                )
                cur.execute("REVOKE ALL ON SCHEMA guardian_role_lab FROM PUBLIC")
                cur.execute(
                    "GRANT USAGE ON SCHEMA guardian_role_lab "
                    "TO guardian_lab_fn_owner, guardian_lab_app"
                )
                cur.execute(
                    """
                    CREATE TABLE guardian_role_lab.permits (
                        permit_id UUID PRIMARY KEY,
                        action TEXT NOT NULL,
                        target TEXT NOT NULL,
                        params_sha256 TEXT NOT NULL
                            CHECK (params_sha256 ~ '^[0-9a-f]{64}$'),
                        expires_at TIMESTAMPTZ NOT NULL,
                        consumed_at TIMESTAMPTZ
                    )
                    """
                )
                cur.execute(
                    "ALTER TABLE guardian_role_lab.permits OWNER TO guardian_lab_table_owner"
                )
                cur.execute(
                    """
                    GRANT SELECT
                        (permit_id, action, target, params_sha256, expires_at, consumed_at),
                        UPDATE (consumed_at)
                    ON TABLE guardian_role_lab.permits TO guardian_lab_fn_owner
                    """
                )
                cur.execute(
                    "GRANT CREATE ON SCHEMA guardian_role_lab TO guardian_lab_fn_owner"
                )
                cur.execute(
                    """
                    CREATE FUNCTION guardian_role_lab.consume_permit(
                        p_permit_id UUID,
                        p_action TEXT,
                        p_target TEXT,
                        p_params_sha256 TEXT
                    )
                    RETURNS BOOLEAN
                    LANGUAGE plpgsql
                    SECURITY DEFINER
                    SET search_path = pg_catalog, pg_temp
                    AS $function$
                    BEGIN
                        UPDATE guardian_role_lab.permits
                           SET consumed_at = clock_timestamp()
                         WHERE permit_id = p_permit_id
                           AND action = p_action
                           AND target = p_target
                           AND params_sha256 = p_params_sha256
                           AND expires_at > clock_timestamp()
                           AND consumed_at IS NULL;
                        RETURN FOUND;
                    END;
                    $function$
                    """
                )
                cur.execute(
                    "ALTER FUNCTION guardian_role_lab.consume_permit(uuid,text,text,text) "
                    "OWNER TO guardian_lab_fn_owner"
                )
                cur.execute(
                    "REVOKE CREATE ON SCHEMA guardian_role_lab FROM guardian_lab_fn_owner"
                )
                cur.execute(
                    "REVOKE ALL ON FUNCTION guardian_role_lab.consume_permit(uuid,text,text,text) "
                    "FROM PUBLIC"
                )
                cur.execute(
                    "GRANT EXECUTE ON FUNCTION guardian_role_lab.consume_permit(uuid,text,text,text) "
                    "TO guardian_lab_app"
                )
                cur.execute(
                    "REVOKE ALL ON TABLE guardian_role_lab.permits FROM PUBLIC, guardian_lab_app"
                )

    def _new_permit(self):
        permit_id = uuid.uuid4()
        action = "payment.create"
        target = "synthetic-account-role-lab"
        params_sha256 = "c" * 64
        expiry = datetime.now(timezone.utc) + timedelta(minutes=2)
        with psycopg.connect(_admin_dsn()) as conn:
            conn.execute(
                """
                INSERT INTO guardian_role_lab.permits
                    (permit_id, action, target, params_sha256, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (permit_id, action, target, params_sha256, expiry),
            )
        return permit_id, action, target, params_sha256

    def test_roles_are_separate_and_non_privileged(self):
        with psycopg.connect(_admin_dsn()) as conn:
            roles = conn.execute(
                """
                SELECT rolname, rolsuper, rolbypassrls, rolcanlogin
                  FROM pg_roles
                 WHERE rolname IN (
                    'guardian_lab_table_owner',
                    'guardian_lab_fn_owner',
                    'guardian_lab_app'
                 )
                """
            ).fetchall()
            self.assertEqual(len(roles), 3)
            role_attributes = {
                name: (is_superuser, bypass_rls, can_login)
                for name, is_superuser, bypass_rls, can_login in roles
            }
            for name, (is_superuser, bypass_rls, _can_login) in role_attributes.items():
                self.assertFalse(is_superuser, f"{name} must not be superuser")
                self.assertFalse(bypass_rls, f"{name} must not bypass RLS")
            self.assertFalse(role_attributes["guardian_lab_table_owner"][2])
            self.assertFalse(role_attributes["guardian_lab_fn_owner"][2])
            self.assertTrue(role_attributes["guardian_lab_app"][2])

            table_owner = conn.execute(
                "SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid = %s::regclass",
                (TABLE,),
            ).fetchone()[0]
            function_owner = conn.execute(
                "SELECT pg_get_userbyid(proowner) FROM pg_proc WHERE oid = %s::regprocedure",
                (FUNCTION,),
            ).fetchone()[0]
            self.assertEqual(table_owner, "guardian_lab_table_owner")
            self.assertEqual(function_owner, "guardian_lab_fn_owner")
            self.assertNotEqual(table_owner, function_owner)

    def test_application_role_cannot_read_or_update_table_directly(self):
        with psycopg.connect(_app_dsn(), autocommit=True) as conn:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute("SELECT * FROM guardian_role_lab.permits")
        with psycopg.connect(_app_dsn(), autocommit=True) as conn:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute(
                    "UPDATE guardian_role_lab.permits SET consumed_at = clock_timestamp()"
                )

    def test_application_role_can_execute_guarded_function_once(self):
        permit = self._new_permit()
        with psycopg.connect(_app_dsn()) as conn:
            first = conn.execute(
                "SELECT guardian_role_lab.consume_permit(%s, %s, %s, %s)",
                permit,
            ).fetchone()[0]
            replay = conn.execute(
                "SELECT guardian_role_lab.consume_permit(%s, %s, %s, %s)",
                permit,
            ).fetchone()[0]
        self.assertTrue(first)
        self.assertFalse(replay)


if __name__ == "__main__":
    unittest.main()
