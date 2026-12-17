"""Restricted executor example. This process receives only the executor DSN."""
from __future__ import annotations

import os
from uuid import UUID

import psycopg

from guardian_pg_gate import consume_permit

EXECUTOR_DSN = os.environ["PG_EXECUTOR_DSN"]
PERMIT_ID = UUID(os.environ["PERMIT_ID"])
ACTION = "ledger.credit"
TARGET = "synthetic-account-001"
PARAMETERS = {
    "amount_minor": 1250,
    "currency": "PHP",
    "reference": "demo-001",
}


def main() -> None:
    # The gate consumption and protected INSERT share this PostgreSQL
    # transaction. If the INSERT fails, permit consumption rolls back too.
    with psycopg.connect(EXECUTOR_DSN) as executor:
        accepted = consume_permit(
            executor,
            permit_id=PERMIT_ID,
            action=ACTION,
            target=TARGET,
            parameters=PARAMETERS,
        )
        if not accepted:
            raise SystemExit("Permit rejected: invalid, expired, mismatched, or already consumed")
        executor.execute(
            """
            INSERT INTO public.guardian_gate_demo_ledger
                (reference, account, amount_minor, currency)
            VALUES (%s, %s, %s, %s)
            """,
            (
                PARAMETERS["reference"],
                TARGET,
                PARAMETERS["amount_minor"],
                PARAMETERS["currency"],
            ),
        )
    print(f"Committed synthetic ledger entry for permit {PERMIT_ID}")


if __name__ == "__main__":
    main()
