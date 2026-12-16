"""Standalone demonstration of an atomic, one-use PostgreSQL permit primitive.

This deliberately does not import or copy Guardian's private implementation.
It tests only the database conditional-update pattern documented in
docs/PUBLIC_CI_LAB.md.
"""
from __future__ import annotations

import multiprocessing
import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone

import psycopg


CONSUME_SQL = """
UPDATE public.guardian_public_permits
   SET consumed_at = clock_timestamp()
 WHERE permit_id = %s
   AND action = %s
   AND target = %s
   AND params_sha256 = %s
   AND expires_at > clock_timestamp()
   AND consumed_at IS NULL
RETURNING permit_id
"""


def _dsn() -> str:
    value = os.environ.get("PG_DSN")
    if not value:
        raise RuntimeError("PG_DSN must point to the disposable PostgreSQL lab")
    return value


def _consume(dsn: str, permit_id: str, action: str, target: str, params_sha256: str) -> bool:
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(CONSUME_SQL, (permit_id, action, target, params_sha256))
            return cur.fetchone() is not None


def _race_worker(dsn, permit_id, action, target, params_sha256, barrier, output):
    try:
        barrier.wait(timeout=15)
        output.put(("ok", _consume(dsn, permit_id, action, target, params_sha256)))
    except BaseException as exc:
        output.put(("error", f"{type(exc).__name__}: {exc}"))


class PublicPostgresPermitPrimitiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with psycopg.connect(_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS public.guardian_public_permits (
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

    def _new_permit(self, *, expires_at=None):
        permit_id = str(uuid.uuid4())
        action = "payment.create"
        target = "synthetic-account-001"
        params_sha256 = "a" * 64
        expiry = expires_at or (datetime.now(timezone.utc) + timedelta(minutes=2))
        with psycopg.connect(_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.guardian_public_permits
                        (permit_id, action, target, params_sha256, expires_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (permit_id, action, target, params_sha256, expiry),
                )
        return permit_id, action, target, params_sha256

    def test_first_consumption_succeeds_and_replay_is_rejected(self):
        permit = self._new_permit()
        self.assertTrue(_consume(_dsn(), *permit))
        self.assertFalse(_consume(_dsn(), *permit))

    def test_exact_action_target_and_parameter_binding_is_required(self):
        permit_id, action, target, params_hash = self._new_permit()
        self.assertFalse(_consume(_dsn(), permit_id, "payment.refund", target, params_hash))
        self.assertFalse(_consume(_dsn(), permit_id, action, "different-account", params_hash))
        self.assertFalse(_consume(_dsn(), permit_id, action, target, "b" * 64))
        self.assertTrue(_consume(_dsn(), permit_id, action, target, params_hash))

    def test_expired_permit_is_rejected(self):
        permit = self._new_permit(
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=5)
        )
        self.assertFalse(_consume(_dsn(), *permit))

    def test_rollback_does_not_consume_the_permit(self):
        permit = self._new_permit()
        conn = psycopg.connect(_dsn())
        try:
            with conn.cursor() as cur:
                cur.execute(CONSUME_SQL, permit)
                self.assertIsNotNone(cur.fetchone())
            conn.rollback()
        finally:
            conn.close()
        self.assertTrue(_consume(_dsn(), *permit))

    def test_twelve_processes_racing_for_one_permit_yield_one_winner(self):
        permit = self._new_permit()
        workers = 12
        ctx = multiprocessing.get_context("spawn")
        barrier = ctx.Barrier(workers)
        output = ctx.Queue()
        processes = [
            ctx.Process(target=_race_worker, args=(_dsn(), *permit, barrier, output))
            for _ in range(workers)
        ]
        try:
            for process in processes:
                process.start()
            results = []
            for _ in range(workers):
                results.append(output.get(timeout=25))
            for process in processes:
                process.join(timeout=10)
                self.assertFalse(process.is_alive(), "worker did not exit")
                self.assertEqual(process.exitcode, 0)
            errors = [result for result in results if result[0] != "ok"]
            self.assertEqual(errors, [], f"worker errors: {errors}")
            winners = sum(1 for _, accepted in results if accepted)
            self.assertEqual(winners, 1, f"expected one winner, got {winners}")
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
            output.close()
            output.join_thread()


if __name__ == "__main__":
    unittest.main()
