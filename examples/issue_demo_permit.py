"""Trusted issuer example. This process receives only the issuer DSN."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import psycopg

from guardian_pg_gate import issue_permit

ISSUER_DSN = os.environ["PG_ISSUER_DSN"]
ACTION = "ledger.credit"
TARGET = "synthetic-account-001"
PARAMETERS = {
    "amount_minor": 1250,
    "currency": "PHP",
    "reference": "demo-001",
}


def main() -> None:
    with psycopg.connect(ISSUER_DSN) as issuer:
        permit_id = issue_permit(
            issuer,
            action=ACTION,
            target=TARGET,
            parameters=PARAMETERS,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        )
    print(permit_id)


if __name__ == "__main__":
    main()
