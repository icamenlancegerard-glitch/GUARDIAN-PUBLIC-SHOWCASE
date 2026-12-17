"""Example: consume a permit and write the protected effect in one DB transaction.

Run after installing the schema and provisioning the example login roles.
The example uses synthetic data only. It does not call an external provider.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import psycopg

from guardian_pg_gate import consume_permit, issue_permit

ADMIN_DSN = os.environ["PG_DSN"]
ISSUER_DSN = os.environ["PG_ISSUER_DSN"]
EXECUTOR_DSN = os.environ["PG_EXECUTOR_DSN"]


def main() -> None:
    action = "ledger.credit"
    target = "synthetic-account-001"
    parameters = {"amount_minor": 1250, "currency": "PHP", "reference": "demo-001"}

    # A trusted issuer service creates this permit. The executor does not
    # receive the issuer credential.
    with psycopg.connect(ISSUER_DSN) as issuer:
        permit_id = issue_permit(
            issuer,
            action=action,
            target=target,
            parameters=parameters,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        )

    # Create a toy protected table as an administrator for this example.
    with psycopg.connect(ADMIN_DSN) as admin:
        admin.execute(
            """
            CREATE TABLE IF NOT EXISTS public.guardian_gate_demo_ledger (
                reference TEXT PRIMARY KEY,
                account TEXT NOT NULL,
                amount_minor BIGINT NOT NULL,
                currency TEXT NOT NULL
            )
            """
        )
        admin.execute(
            "GRANT INSERT ON public.guardian_gate_demo_ledger TO guardian_gate_executor"
        )

    # The consume operation and the protected DB write share one transaction.
    # If the INSERT fails or this transaction rolls back, permit consumption
    # rolls back too. The caller must not perform external side effects here.
    with psycopg.connect(EXECUTOR_DSN) as executor:
        accepted = consume_permit(
            executor,
            permit_id=permit_id,
            action=action,
            target=target,
            parameters=parameters,
        )
        if not accepted:
            raise RuntimeError("Permit rejected: invalid, expired, mismatched, or already consumed")
        executor.execute(
            """
            INSERT INTO public.guardian_gate_demo_ledger
                (reference, account, amount_minor, currency)
            VALUES (%s, %s, %s, %s)
            """,
            (
                parameters["reference"],
                target,
                parameters["amount_minor"],
                parameters["currency"],
            ),
        )

    print(f"Committed synthetic ledger entry for permit {permit_id}")


if __name__ == "__main__":
    main()
