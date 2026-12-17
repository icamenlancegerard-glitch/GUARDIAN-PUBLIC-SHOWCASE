"""Integration tests for the installable guardian-pg-gate reference package."""
from __future__ import annotations

import multiprocessing
import os
import unittest
from pathlib import Path
import uuid
from datetime import datetime, timedelta, timezone

import psycopg

from guardian_pg_gate import (
    PermitInputError,
    consume_permit,
    install_schema,
    issue_permit,
    parameters_json,
    parameters_sha256,
    revoke_permit,
)


def admin_dsn() -> str:
    value = os.environ.get("PG_DSN")
    if not value:
        raise RuntimeError("PG_DSN must point to the disposable PostgreSQL lab")
    return value



def _consume_gate_worker(dsn, permit_id, parameters, barrier, output):
    try:
        barrier.wait(timeout=15)
        with psycopg.connect(dsn) as conn:
            conn.execute("SET ROLE guardian_gate_function_owner")
            accepted = consume_permit(
                conn,
                permit_id=permit_id,
                action="ledger.credit",
                target="synthetic-account-001",
                parameters=parameters,
            )
        output.put(("ok", accepted))
    except BaseException as exc:
        output.put(("error", f"{type(exc).__name__}: {exc}"))


class PublicPackageIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with psycopg.connect(admin_dsn()) as conn:
            install_schema(conn)
            demo_sql = Path(__file__).resolve().parents[2] / "examples" / "setup_demo.sql"
            conn.execute(demo_sql.read_text(encoding="utf-8"), prepare=False)

    def _issue(self, *, expires_at=None):
        params = {
            "amount_minor": 1250,
            "currency": "PHP",
            "reference": f"test-{uuid.uuid4()}",
        }
        with psycopg.connect(admin_dsn()) as conn:
            permit_id = issue_permit(
                conn,
                action="ledger.credit",
                target="synthetic-account-001",
                parameters=params,
                expires_at=expires_at or datetime.now(timezone.utc) + timedelta(minutes=2),
            )
        return permit_id, params

    def test_public_api_first_use_and_replay(self):
        permit_id, params = self._issue()
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_function_owner")
            self.assertTrue(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="synthetic-account-001", parameters=params,
            ))
            self.assertFalse(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="synthetic-account-001", parameters=params,
            ))

    def test_public_api_rejects_action_target_and_parameter_mismatch(self):
        permit_id, params = self._issue()
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_function_owner")
            self.assertFalse(consume_permit(
                conn, permit_id=permit_id, action="ledger.debit",
                target="synthetic-account-001", parameters=params,
            ))
            self.assertFalse(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="other-account", parameters=params,
            ))
            self.assertFalse(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="synthetic-account-001", parameters={**params, "amount_minor": 9999},
            ))
            self.assertTrue(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="synthetic-account-001", parameters=params,
            ))

    def test_public_api_rollback_preserves_permit_and_same_transaction_effect(self):
        permit_id, params = self._issue()
        encoded = parameters_json(params)
        digest = parameters_sha256(params)
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_executor")
            try:
                with conn.transaction():
                    accepted = conn.execute(
                        "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                        (permit_id, "synthetic-account-001", encoded, digest),
                    ).fetchone()[0]
                    self.assertTrue(accepted)
                    raise RuntimeError("simulate protected database transaction failure")
            except RuntimeError:
                pass
            accepted = conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (permit_id, "synthetic-account-001", encoded, digest),
            ).fetchone()[0]
            self.assertTrue(accepted)
        with psycopg.connect(admin_dsn()) as admin:
            count = admin.execute(
                "SELECT count(*) FROM guardian_gate_demo.ledger_entries WHERE reference = %s",
                (params["reference"],),
            ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_executor_role_cannot_access_tables_and_uses_protected_action(self):
        permit_id, params = self._issue()
        encoded = parameters_json(params)
        digest = parameters_sha256(params)
        with psycopg.connect(admin_dsn(), autocommit=True) as conn:
            conn.execute("SET ROLE guardian_gate_executor")
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute("SELECT * FROM guardian_gate.permits")
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute(
                    "INSERT INTO guardian_gate_demo.ledger_entries "
                    "(reference, account, amount_minor, currency) VALUES (%s, %s, %s, %s)",
                    (params["reference"], "synthetic-account-001", 1250, "PHP"),
                )
            # A forged parameter JSON/digest pairing is rejected without
            # consuming the valid permit.
            self.assertFalse(conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (permit_id, "synthetic-account-001", encoded + " ", digest),
            ).fetchone()[0])
            # A target mismatch is rejected at the protected resource boundary.
            self.assertFalse(conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (permit_id, "other-account", encoded, digest),
            ).fetchone()[0])
            self.assertTrue(conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (permit_id, "synthetic-account-001", encoded, digest),
            ).fetchone()[0])
            self.assertFalse(conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (permit_id, "synthetic-account-001", encoded, digest),
            ).fetchone()[0])
        with psycopg.connect(admin_dsn()) as admin:
            count = admin.execute(
                "SELECT count(*) FROM guardian_gate_demo.ledger_entries WHERE reference = %s",
                (params["reference"],),
            ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_issuer_can_create_permit_but_executor_cannot(self):
        params = {"amount_minor": 1250}
        expiry = datetime.now(timezone.utc) + timedelta(minutes=2)
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_issuer")
            permit_id = issue_permit(
                conn, action="ledger.credit", target="issuer-role-test",
                parameters=params, expires_at=expiry,
            )
        with psycopg.connect(admin_dsn(), autocommit=True) as conn:
            conn.execute("SET ROLE guardian_gate_executor")
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                issue_permit(
                    conn, action="ledger.credit", target="executor-must-not-issue",
                    parameters=params, expires_at=expiry,
                )
        with psycopg.connect(admin_dsn()) as admin:
            self.assertTrue(consume_permit(
                admin, permit_id=permit_id, action="ledger.credit",
                target="issuer-role-test", parameters=params,
            ))


    def test_issuer_can_revoke_but_executor_cannot_and_revoked_permit_is_rejected(self):
        permit_id, params = self._issue()
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_issuer")
            self.assertTrue(revoke_permit(conn, permit_id=permit_id))
            self.assertFalse(revoke_permit(conn, permit_id=permit_id))
        with psycopg.connect(admin_dsn(), autocommit=True) as conn:
            conn.execute("SET ROLE guardian_gate_executor")
            self.assertFalse(conn.execute(
                "SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)",
                (
                    permit_id, "synthetic-account-001",
                    parameters_json(params), parameters_sha256(params),
                ),
            ).fetchone()[0])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                revoke_permit(conn, permit_id=permit_id)

    def test_issuer_and_executor_roles_are_non_login_and_unprivileged(self):
        with psycopg.connect(admin_dsn()) as conn:
            rows = conn.execute(
                """
                SELECT rolname, rolcanlogin, rolsuper, rolcreatedb,
                       rolcreaterole, rolbypassrls
                  FROM pg_roles
                 WHERE rolname IN (
                    'guardian_gate_table_owner', 'guardian_gate_function_owner',
                    'guardian_gate_issuer', 'guardian_gate_executor'
                 )
                """
            ).fetchall()
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertFalse(row[1], row[0])
            self.assertFalse(row[2], row[0])
            self.assertFalse(row[3], row[0])
            self.assertFalse(row[4], row[0])
            self.assertFalse(row[5], row[0])


    def test_package_function_race_has_exactly_one_winner(self):
        permit_id, params = self._issue()
        workers = 12
        ctx = multiprocessing.get_context("spawn")
        barrier = ctx.Barrier(workers)
        output = ctx.Queue()
        processes = [
            ctx.Process(
                target=_consume_gate_worker,
                args=(admin_dsn(), permit_id, params, barrier, output),
            )
            for _ in range(workers)
        ]
        try:
            for process in processes:
                process.start()
            results = [output.get(timeout=30) for _ in range(workers)]
            for process in processes:
                process.join(timeout=10)
                self.assertFalse(process.is_alive(), "gate worker did not exit")
                self.assertEqual(process.exitcode, 0)
            errors = [item for item in results if item[0] != "ok"]
            self.assertEqual(errors, [], f"gate worker errors: {errors}")
            winners = sum(1 for _, accepted in results if accepted)
            self.assertEqual(winners, 1, f"expected one gate winner, got {winners}")
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
            output.close()
            output.join_thread()

    def test_package_function_has_fixed_search_path_and_narrow_grants(self):
        with psycopg.connect(admin_dsn()) as conn:
            row = conn.execute(
                """
                SELECT p.prosecdef, p.proconfig,
                       pg_get_userbyid(p.proowner),
                       has_function_privilege('guardian_gate_function_owner', p.oid, 'EXECUTE'),
                       has_function_privilege('guardian_gate_executor', p.oid, 'EXECUTE'),
                       EXISTS (
                           SELECT 1
                             FROM aclexplode(
                                 COALESCE(p.proacl, acldefault('f', p.proowner))
                             ) acl
                            WHERE acl.grantee = 0
                              AND acl.privilege_type = 'EXECUTE'
                       )
                  FROM pg_proc p
                 WHERE p.oid = 'guardian_gate.consume_permit(uuid,text,text,text)'::regprocedure
                """
            ).fetchone()
        self.assertTrue(row[0])
        self.assertIn("search_path=pg_catalog, pg_temp", row[1] or [])
        self.assertEqual(row[2], "guardian_gate_function_owner")
        self.assertTrue(row[3])
        self.assertFalse(row[4], "executor must not call the low-level consume function directly")
        self.assertFalse(row[5], "PUBLIC must not have EXECUTE")

    def test_protected_action_function_has_fixed_search_path_and_narrow_grants(self):
        with psycopg.connect(admin_dsn()) as conn:
            row = conn.execute(
                """
                SELECT p.prosecdef, p.proconfig,
                       pg_get_userbyid(p.proowner),
                       has_function_privilege('guardian_gate_executor', p.oid, 'EXECUTE'),
                       EXISTS (
                           SELECT 1
                             FROM aclexplode(
                                 COALESCE(p.proacl, acldefault('f', p.proowner))
                             ) acl
                            WHERE acl.grantee = 0
                              AND acl.privilege_type = 'EXECUTE'
                       ),
                       pg_get_function_arguments(p.oid),
                       has_table_privilege(
                           'guardian_gate_executor',
                           'guardian_gate_demo.ledger_entries',
                           'INSERT'
                       )
                  FROM pg_proc p
                 WHERE p.oid = 'guardian_gate.apply_demo_credit(uuid,text,text,text)'::regprocedure
                """
            ).fetchone()
        self.assertTrue(row[0])
        self.assertIn("search_path=pg_catalog, pg_temp", row[1] or [])
        self.assertEqual(row[2], "guardian_gate_function_owner")
        self.assertTrue(row[3])
        self.assertFalse(row[4], "PUBLIC must not have EXECUTE")
        self.assertNotIn("p_action", row[5])
        self.assertFalse(row[6], "executor must not have direct INSERT privilege")

    def test_parameters_digest_is_stable_and_rejects_non_json_values(self):
        self.assertEqual(
            parameters_sha256({"b": 2, "a": 1}),
            parameters_sha256({"a": 1, "b": 2}),
        )
        with self.assertRaises(PermitInputError):
            parameters_sha256({"not_json": object()})

    def test_expired_permit_is_rejected(self):
        permit_id, params = self._issue()
        with psycopg.connect(admin_dsn()) as admin:
            admin.execute(
                "UPDATE guardian_gate.permits "
                "SET expires_at = clock_timestamp() - interval '5 seconds' "
                "WHERE permit_id = %s",
                (permit_id,),
            )
        with psycopg.connect(admin_dsn()) as conn:
            conn.execute("SET ROLE guardian_gate_function_owner")
            self.assertFalse(consume_permit(
                conn, permit_id=permit_id, action="ledger.credit",
                target="synthetic-account-001", parameters=params,
            ))


if __name__ == "__main__":
    unittest.main()
