"""Standalone demonstration of an atomic, one-use PostgreSQL permit primitive.

This deliberately does not import or copy Guardian's private implementation.
It tests only the database conditional-update pattern documented in
docs/PUBLIC_CI_LAB.md.
"""
from __future__ import annotations

import multiprocessing
import os
import signal
import time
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


def _hold_uncommitted_update(dsn, permit, application_name, ready):
    """Consume inside an open transaction, signal the parent, then stay alive."""
    conn = psycopg.connect(dsn, application_name=application_name)
    try:
        with conn.cursor() as cur:
            cur.execute(CONSUME_SQL, permit)
            accepted = cur.fetchone() is not None
        ready.send(accepted)
        while True:
            time.sleep(1)
    finally:
        conn.close()


def _hold_row_update_lock(dsn, permit_id, application_name, ready, release):
    """Update a row version and hold its transaction open until released."""
    with psycopg.connect(dsn, application_name=application_name) as conn:
        conn.execute(
            "UPDATE public.guardian_public_permits SET target = target WHERE permit_id = %s",
            (permit_id,),
        )
        ready.send(True)
        release.recv()


def _consume_in_named_process(dsn, permit, application_name, result):
    with psycopg.connect(dsn, application_name=application_name) as conn:
        with conn.cursor() as cur:
            cur.execute(CONSUME_SQL, permit)
            accepted = cur.fetchone() is not None
        result.send(accepted)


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

    @unittest.skipUnless(hasattr(signal, "SIGKILL"), "requires POSIX SIGKILL")
    def test_sigkill_of_client_before_commit_rolls_back_consumption(self):
        permit = self._new_permit()
        application_name = f"guardian-public-crash-{uuid.uuid4().hex}"
        ctx = multiprocessing.get_context("spawn")
        parent_ready, child_ready = ctx.Pipe(duplex=False)
        process = ctx.Process(
            target=_hold_uncommitted_update,
            args=(_dsn(), permit, application_name, child_ready),
        )
        try:
            process.start()
            child_ready.close()
            self.assertTrue(parent_ready.poll(15), "worker did not reach the uncommitted update")
            self.assertTrue(parent_ready.recv(), "worker did not successfully update the permit")
            os.kill(process.pid, signal.SIGKILL)
            process.join(timeout=10)
            self.assertFalse(process.is_alive(), "SIGKILL did not stop the worker")
            self.assertEqual(process.exitcode, -signal.SIGKILL)

            # Wait until PostgreSQL has observed the lost client connection and
            # cleaned up its still-open transaction before checking the permit.
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                with psycopg.connect(_dsn()) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT count(*) FROM pg_stat_activity WHERE application_name = %s",
                            (application_name,),
                        )
                        active = cur.fetchone()[0]
                if active == 0:
                    break
                time.sleep(0.05)
            self.assertEqual(active, 0, "PostgreSQL still reports the killed worker connection")
            self.assertTrue(
                _consume(_dsn(), *permit),
                "permit should remain usable after PostgreSQL rolls back the killed client's transaction",
            )
        finally:
            parent_ready.close()
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)

    def test_permit_that_expires_while_waiting_for_row_lock_is_rejected(self):
        expiry = datetime.now(timezone.utc) + timedelta(seconds=5)
        permit = self._new_permit(expires_at=expiry)
        permit_id = permit[0]
        lock_app = f"guardian-public-lock-{uuid.uuid4().hex}"
        consume_app = f"guardian-public-waiter-{uuid.uuid4().hex}"
        ctx = multiprocessing.get_context("spawn")
        lock_ready_recv, lock_ready_send = ctx.Pipe(duplex=False)
        release_recv, release_send = ctx.Pipe(duplex=False)
        result_recv, result_send = ctx.Pipe(duplex=False)
        locker = ctx.Process(
            target=_hold_row_update_lock,
            args=(_dsn(), permit_id, lock_app, lock_ready_send, release_recv),
        )
        consumer = ctx.Process(
            target=_consume_in_named_process,
            args=(_dsn(), permit, consume_app, result_send),
        )
        release_sent = False
        try:
            locker.start()
            lock_ready_send.close()
            release_recv.close()
            self.assertTrue(lock_ready_recv.poll(10), "row-lock holder did not start")
            self.assertTrue(lock_ready_recv.recv())

            consumer.start()
            result_send.close()

            # Confirm the consumer statement has passed its initial checks and
            # is waiting on the row lock before the permit expires.
            deadline = time.monotonic() + 10
            waiting = False
            while time.monotonic() < deadline:
                with psycopg.connect(_dsn()) as conn:
                    row = conn.execute(
                        """
                        SELECT wait_event_type
                          FROM pg_stat_activity
                         WHERE application_name = %s
                        """,
                        (consume_app,),
                    ).fetchone()
                if row and row[0] == "Lock":
                    waiting = True
                    break
                time.sleep(0.05)
            self.assertTrue(waiting, "consumer never waited on the permit row lock")

            while datetime.now(timezone.utc) <= expiry + timedelta(milliseconds=200):
                time.sleep(0.05)

            release_send.send(True)
            release_sent = True
            locker.join(timeout=10)
            self.assertFalse(locker.is_alive(), "row-lock holder did not exit")
            self.assertEqual(locker.exitcode, 0)

            self.assertTrue(result_recv.poll(10), "consumer did not finish after lock release")
            accepted = result_recv.recv()
            consumer.join(timeout=10)
            self.assertFalse(consumer.is_alive(), "consumer did not exit")
            self.assertEqual(consumer.exitcode, 0)
            self.assertFalse(
                accepted,
                "permit must be rejected when it expires while the UPDATE waits for a row lock",
            )
        finally:
            if not release_sent and locker.is_alive():
                release_send.send(True)
            for process in (locker, consumer):
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
            for pipe in (lock_ready_recv, release_send, result_recv):
                pipe.close()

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
