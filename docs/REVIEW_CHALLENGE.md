# Public PostgreSQL Lab — Reproduction and Adversarial Test Guide

## Purpose

This guide gives developers a direct path to run the public synthetic PostgreSQL lab, inspect its assertions, and try to falsify the narrow behaviors it tests.

The lab is standalone. It does not import or test Guardian's private implementation.

## Reproducible checkpoint

- Repository: `icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE`
- Main checkpoint: `351b788870514371cc6460f5974dd07809d7c0ba`
- Tested PR head: `bad7c712a9e800b4142f0821e8a1e3e0e2bb0a1a`
- PostgreSQL image: `postgres:16.16-bookworm`
- Python: `3.12.16`
- Dependency: `psycopg[binary]==3.2.6`
- CI run #11: [17/17 passed](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50027666407)
- CI run #12: [17/17 passed](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50028030444)

For copy-paste setup, use the [Quickstart](QUICKSTART.md).

## Behaviors under test

1. A conditional database UPDATE allows only one successful consumption of a synthetic permit.
2. Replays and wrong action, target, or parameter digest are rejected.
3. Expired permits are rejected.
4. Explicit rollback leaves a permit available for a later valid consumption.
5. A client process killed before COMMIT leaves its open transaction to be rolled back when PostgreSQL detects the disconnected session.
6. A permit that expires while waiting on a row lock is rejected after the lock is released.
7. Twelve independent processes racing for one permit produce one winner.
8. A restricted application login cannot directly read or mutate the protected toy table.
9. The application login can execute only the narrowly granted SECURITY DEFINER function.
10. The function uses a fixed search path and protected ownership/grants; temporary-object shadowing does not redirect its schema-qualified table operation.
11. The application login cannot create objects in the protected schema, replace the function, assume owner roles, or inherit PUBLIC EXECUTE through the tested default privileges.

The test suite contains 17 assertions/tests across the atomic permit, role-boundary, and SECURITY DEFINER groups. The list above describes behavior categories, not a one-to-one test count.

## Attack surface to inspect

- Can two independent clients both consume the same permit?
- Can an expired permit pass after waiting on a row lock?
- Can action, target, or parameter data be substituted?
- Can the restricted login access or mutate the backing table directly?
- Can it create objects in the protected schema or replace/reassign the guarded function?
- Can temporary objects influence the function's table resolution?
- Are function ownership, search path, grants, and role membership narrower than the test assumes?
- Does cleanup remain repeatable after a prior test run?
- Does behavior change on another PostgreSQL release or under a different isolation level?

These are concrete test directions. A question listed here is not automatically a verified property; inspect the corresponding test and implementation before drawing a conclusion.

## Boundaries

The lab does not establish:

- Guardian's private schema, roles, migrations, functions, or full lifecycle.
- Ed25519 verification, signing-key custody, issuer authentication, or policy correctness.
- RLS policy correctness (the public toy role-boundary table does not enable RLS).
- Database-server crash recovery, storage failure, failover, or power-loss behavior.
- Resistance to a PostgreSQL superuser, DBA, compromised host, or compromised trust root.
- Real provider delivery, external idempotency, reconciliation, or exactly-once external effects.
- Production deployment security, certification, or universal bypass resistance.

A passing run applies only to the exact public code, tests, runtime, and database version recorded above.

## Report a reproducible defect

Open a [repository issue](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/issues/new) with:

- Exact commit SHA and PostgreSQL version.
- The smallest reproduction or failing test.
- Expected behavior versus observed behavior.
- Sanitized output.
- Whether the issue is a test defect, PostgreSQL behavior, or a limitation in the demonstrated pattern.

Never include credentials, private Guardian source, private logs, production data, or third-party secrets.
