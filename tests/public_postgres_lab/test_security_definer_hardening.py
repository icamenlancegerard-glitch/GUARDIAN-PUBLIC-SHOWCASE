"""Adversarial tests for a synthetic PostgreSQL SECURITY DEFINER boundary.

This test kit is intentionally separate from Guardian's private implementation.
It provisions disposable roles/schema in the public CI database only.
"""
from __future__ import annotations

import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

import psycopg


SCHEMA = "guardian_hardening_lab"
TABLE = f"{SCHEMA}.permits"
FUNCTION = f"{SCHEMA}.consume_permit(uuid,text,text,text)"
APP_ROLE = "guardian_lab_app"
FN_OWNER = "guardian_hardening_fn_owner"
TABLE_OWNER = "guardian_hardening_table_owner"


def admin_dsn() -> str:
    value = os.environ.get("PG_DSN")
    if not value:
        raise RuntimeError("PG_DSN must point to a disposable PostgreSQL lab database")
    return value


def app_dsn() -> str:
    value = os.environ.get("PG_APP_DSN")
    if not value:
        raise RuntimeError("PG_APP_DSN must point to the restricted lab application role")
    return value


class SecurityDefinerHardeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The CI service is disposable. These names are reserved for this lab.
        with psycopg.connect(admin_dsn(), autocommit=True) as conn:
            conn.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
            app_exists = conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_ROLE,)
            ).fetchone()
            if not app_exists:
                conn.execute(
                    f"CREATE ROLE {APP_ROLE} LOGIN NOSUPERUSER NOBYPASSRLS "
                    "PASSWORD 'disposable-app-only'"
                )
            # Remove role-owned objects and default-privilege entries left
            # by earlier runs before dropping the dedicated lab roles.
            for role in (FN_OWNER, TABLE_OWNER):
                exists = conn.execute(
                    "SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)
                ).fetchone()
                if exists:
                    conn.execute(f"DROP OWNED BY {role}")
                    conn.execute(f"DROP ROLE {role}")
            conn.execute(
                f"CREATE ROLE {TABLE_OWNER} NOLOGIN NOSUPERUSER NOCREATEDB "
                "NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS"
            )
            conn.execute(
                f"CREATE ROLE {FN_OWNER} NOLOGIN NOSUPERUSER NOCREATEDB "
                "NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS"
            )
            conn.execute(f"CREATE SCHEMA {SCHEMA} AUTHORIZATION {TABLE_OWNER}")
            conn.execute(f"REVOKE ALL ON SCHEMA {SCHEMA} FROM PUBLIC")
            conn.execute(f"GRANT USAGE ON SCHEMA {SCHEMA} TO {FN_OWNER}, {APP_ROLE}")
            conn.execute(f"GRANT CREATE ON SCHEMA {SCHEMA} TO {FN_OWNER}")
            conn.execute(
                f"""
                CREATE TABLE {TABLE} (
                    permit_id UUID PRIMARY KEY,
                    action TEXT NOT NULL,
                    target TEXT NOT NULL,
                    params_sha256 TEXT NOT NULL,
                    expires_at TIMESTAMPTZ NOT NULL,
                    consumed_at TIMESTAMPTZ
                )
                """
            )
            conn.execute(
                f"GRANT SELECT (permit_id, action, target, params_sha256, expires_at, consumed_at), "
                f"UPDATE (consumed_at) ON {TABLE} TO {FN_OWNER}"
            )
            conn.execute(
                f"ALTER DEFAULT PRIVILEGES FOR ROLE {FN_OWNER} IN SCHEMA {SCHEMA} "
                "REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC"
            )
            conn.execute(f"SET ROLE {FN_OWNER}")
            conn.execute(
                f"""
                CREATE FUNCTION {SCHEMA}.consume_permit(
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
                    UPDATE {TABLE}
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
            conn.execute("RESET ROLE")
            conn.execute(f"REVOKE CREATE ON SCHEMA {SCHEMA} FROM {FN_OWNER}")
            conn.execute(f"REVOKE ALL ON FUNCTION {FUNCTION} FROM PUBLIC")
            conn.execute(f"GRANT EXECUTE ON FUNCTION {FUNCTION} TO {APP_ROLE}")
            conn.execute(f"REVOKE ALL ON {TABLE} FROM PUBLIC, {APP_ROLE}")

    def create_permit(self):
        permit_id = uuid.uuid4()
        action = "payment.create"
        target = "synthetic-hardening-target"
        digest = "d" * 64
        expires = datetime.now(timezone.utc) + timedelta(minutes=2)
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute(
                f"INSERT INTO {TABLE} "
                "(permit_id, action, target, params_sha256, expires_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                (permit_id, action, target, digest, expires),
            )
        return permit_id, action, target, digest

    def test_app_cannot_create_objects_in_protected_schema(self):
        with psycopg.connect(app_dsn(), autocommit=True) as conn:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute(f"CREATE TABLE {SCHEMA}.attacker_table (id integer)")

    def test_app_cannot_replace_drop_or_reassign_protected_function(self):
        statements = [
            f"CREATE OR REPLACE FUNCTION {SCHEMA}.consume_permit() "
            "RETURNS integer LANGUAGE sql AS 'SELECT 1'",
            f"DROP FUNCTION {FUNCTION}",
            f"ALTER FUNCTION {FUNCTION} OWNER TO {APP_ROLE}",
        ]
        for statement in statements:
            with self.subTest(statement=statement):
                with psycopg.connect(app_dsn(), autocommit=True) as conn:
                    with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                        conn.execute(statement)

    def test_temp_object_shadowing_does_not_change_protected_table_target(self):
        permit = self.create_permit()
        with psycopg.connect(app_dsn()) as conn:
            conn.execute(
                "CREATE TEMP TABLE permits (permit_id uuid, consumed_at timestamptz)"
            )
            conn.execute(
                "INSERT INTO pg_temp.permits (permit_id) VALUES (%s)", (permit[0],)
            )
            result = conn.execute(
                f"SELECT {SCHEMA}.consume_permit(%s, %s, %s, %s)", permit
            ).fetchone()[0]
            temp_value = conn.execute(
                "SELECT consumed_at FROM pg_temp.permits WHERE permit_id = %s",
                (permit[0],),
            ).fetchone()[0]
        with psycopg.connect(admin_dsn()) as conn:
            protected_value = conn.execute(
                f"SELECT consumed_at FROM {TABLE} WHERE permit_id = %s",
                (permit[0],),
            ).fetchone()[0]
        self.assertTrue(result)
        self.assertIsNone(temp_value)
        self.assertIsNotNone(protected_value)

    def test_function_is_security_definer_with_fixed_search_path_and_narrow_grants(self):
        with psycopg.connect(admin_dsn()) as conn:
            row = conn.execute(
                """
                SELECT p.prosecdef, p.proconfig,
                       pg_get_userbyid(p.proowner),
                       has_function_privilege(%s, p.oid, 'EXECUTE'),
                       EXISTS (
                           SELECT 1
                             FROM aclexplode(
                                 COALESCE(p.proacl, acldefault('f', p.proowner))
                             ) acl
                            WHERE acl.grantee = 0
                              AND acl.privilege_type = 'EXECUTE'
                       )
                  FROM pg_proc p
                 WHERE p.oid = %s::regprocedure
                """,
                (APP_ROLE, FUNCTION),
            ).fetchone()
        self.assertTrue(row[0])
        self.assertIn("search_path=pg_catalog, pg_temp", row[1] or [])
        self.assertEqual(row[2], FN_OWNER)
        self.assertTrue(row[3])
        self.assertFalse(row[4], "PUBLIC must not have EXECUTE")

    def test_application_role_has_no_direct_table_privileges(self):
        with psycopg.connect(app_dsn(), autocommit=True) as conn:
            for sql in (
                f"SELECT * FROM {TABLE}",
                f"INSERT INTO {TABLE} "
                "(permit_id, action, target, params_sha256, expires_at) "
                "VALUES (gen_random_uuid(), 'x', 'y', repeat('a', 64), now())",
                f"UPDATE {TABLE} SET consumed_at = now()",
                f"DELETE FROM {TABLE}",
            ):
                with self.subTest(sql=sql):
                    with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                        conn.execute(sql)

    def test_app_cannot_assume_owner_roles_and_roles_are_unprivileged(self):
        with psycopg.connect(admin_dsn()) as conn:
            rows = conn.execute(
                """
                SELECT rolname, rolsuper, rolcreatedb, rolcreaterole,
                       rolcanlogin, rolbypassrls
                  FROM pg_roles
                 WHERE rolname IN (%s, %s)
                """,
                (FN_OWNER, TABLE_OWNER),
            ).fetchall()
            memberships = conn.execute(
                "SELECT pg_has_role(%s, %s, 'MEMBER'), "
                "pg_has_role(%s, %s, 'MEMBER')",
                (APP_ROLE, FN_OWNER, APP_ROLE, TABLE_OWNER),
            ).fetchone()
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertFalse(row[1], row[0])
            self.assertFalse(row[2], row[0])
            self.assertFalse(row[3], row[0])
            self.assertFalse(row[4], row[0])
            self.assertFalse(row[5], row[0])
        self.assertEqual(memberships, (False, False))
        with psycopg.connect(app_dsn(), autocommit=True) as conn:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute(f"SET ROLE {FN_OWNER}")

    def test_function_owner_default_privileges_do_not_grant_public_execute(self):
        with psycopg.connect(admin_dsn()) as conn:
            row = conn.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                      FROM pg_default_acl d
                      JOIN pg_namespace n ON n.oid = d.defaclnamespace
                      CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
                     WHERE d.defaclrole = (SELECT oid FROM pg_roles WHERE rolname = %s)
                       AND n.nspname = %s
                       AND d.defaclobjtype = 'f'
                       AND acl.grantee = 0
                       AND acl.privilege_type = 'EXECUTE'
                )
                """,
                (FN_OWNER, SCHEMA),
            ).fetchone()[0]
        self.assertFalse(row, "new functions must not receive PUBLIC EXECUTE by default")


if __name__ == "__main__":
    unittest.main()
