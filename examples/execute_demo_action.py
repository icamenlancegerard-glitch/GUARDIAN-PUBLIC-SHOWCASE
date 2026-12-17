"""Restricted executor example: invoke the protected database action function only."""
from __future__ import annotations

import os
from uuid import UUID

import psycopg

from guardian_pg_gate import parameters_json, parameters_sha256

EXECUTOR_DSN = os.environ["PG_EXECUTOR_DSN"]
PERMIT_ID = UUID(os.environ["PERMIT_ID"])
TARGET = "synthetic-account-001"
PARAMETERS = {
    "amount_minor": 1250,
    "currency": "PHP",
    "reference": "demo-001",
}


def main() -> None:
    # The executor has no direct INSERT privilege on the ledger. The protected
    # SECURITY DEFINER function validates the permit, consumes it, and writes
    # the ledger row within this one PostgreSQL transaction.
    encoded_parameters = parameters_json(PARAMETERS)
    digest = parameters_sha256(PARAMETERS)

    with psycopg.connect(EXECUTOR_DSN) as executor:
        accepted = executor.execute(
            """
            SELECT guardian_gate.apply_demo_credit(%s, %s, %s, %s)
            """,
            (PERMIT_ID, TARGET, encoded_parameters, digest),
        ).fetchone()[0]
        if not accepted:
            raise SystemExit("Protected action rejected: permit invalid, expired, revoked, replayed, or mismatched")

    print(f"Committed synthetic ledger entry for permit {PERMIT_ID}")


if __name__ == "__main__":
    main()
