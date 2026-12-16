# Public PostgreSQL CI Lab

## Purpose

This repository now contains a small, independently runnable PostgreSQL lab
for one narrow property: a conditional database update can make a permit
consumption operation single-use under concurrent requests.

The lab uses synthetic identifiers, a disposable PostgreSQL 16.16 service, a
pinned Python 3.12.16 runtime, and a test-only database account. The workflow
pins its GitHub Actions dependencies to full commit SHAs and requests only
read access to repository contents. It does not connect to Guardian's private source
repository, payment providers, live accounts, or production data.

## Run in GitHub Actions

The workflow is:

`.github/workflows/public-postgres-permit-lab.yml`

It runs on pull requests and pushes to `main` when the lab files change, and
can also be started manually with `workflow_dispatch`. It requests only
`contents: read` and uses no repository secrets.

## Run locally

Requirements: Python 3.12.16 and a disposable PostgreSQL 16.16 database.

```bash
python -m pip install -r tests/public_postgres_lab/requirements.txt
export PG_DSN='postgresql://USER:PASSWORD@HOST:5432/DATABASE'
python -m unittest discover -s tests/public_postgres_lab -p 'test_*.py' -v
```

The database user needs permission to create the test table. Use a disposable
database only; the test creates `public.guardian_public_permits`.

## What the tests exercise

- First consumption succeeds; replay is rejected.
- Action, target, and parameter-digest bindings must match exactly.
- Expired permits are rejected using PostgreSQL's clock.
- An explicit transaction rollback leaves the permit unconsumed.
- Killing a client process with SIGKILL after its UPDATE but before COMMIT causes
  PostgreSQL to roll back that disconnected session's open transaction; the
  permit can then be consumed by a new client.
- A permit that expires while its UPDATE is blocked by another transaction's row lock is rejected after the lock is released.
- Twelve independent processes racing for one permit produce one winner.
- A separate non-superuser application role cannot directly read or update the
  permit table, but can execute a narrowly granted SECURITY DEFINER function.
- The function owner and table owner are distinct non-login, non-superuser roles;
  neither has BYPASSRLS. The function owner receives only the table privileges
  needed for the guarded update.

The central operation is one conditional `UPDATE ... WHERE consumed_at IS NULL
... RETURNING` statement. PostgreSQL row locking and predicate re-evaluation
make the update atomic for this test scenario. The lock-contention test also
checks that the expiry predicate is evaluated against the database clock after
a blocked UPDATE resumes, rather than accepting a permit that expired while
waiting.

The SIGKILL test kills the client process, not the PostgreSQL server. It checks
that after PostgreSQL observes the lost client connection, the uncommitted
transaction is rolled back. It is not a database-server crash, storage-failure,
failover, or power-loss test.

The role-boundary demonstration uses a separate application login. The CI
superuser provisions the toy roles and schema, but the application tests connect
as `guardian_lab_app`. The function is owned by a non-login function-owner role
that is not the table owner. The app role receives schema USAGE and function
EXECUTE, but no direct table privileges.

This is an intentionally small example of PostgreSQL privilege separation. It
does not reproduce Guardian's private role names, grants, schema, or function
implementation. Although the roles are checked for `NOSUPERUSER` and
`NOBYPASSRLS`, the toy table does not enable row-level security, so the tests
do not establish RLS policy correctness or resistance to a database
administrator.

## What this does NOT establish

This is a standalone database-primitive demonstration, **not a test of
Guardian's private implementation**. It does not test or establish:

- Ed25519 signature verification or key custody.
- Authentication of the issuer, adapter, worker, or human approver.
- Guardian's policy engine, API, application adapter, or full authorization
  lifecycle.
- Guardian's private privilege separation, RLS policy correctness,
  SECURITY DEFINER implementation, or resistance to a database
  administrator/superuser. The public toy role lab checks only its own
  narrowly defined grants and role attributes.
- Provider idempotency, real external delivery, reconciliation, or exactly-once
  effects.
- Production deployment security or independent security review.

A green CI run means only that these exact synthetic tests passed against the
recorded workflow revision, Python runtime, and PostgreSQL image. It is not a Guardian security
certification or production-security claim.

## Relationship to Guardian

The public showcase remains a sanitized project repository. Guardian's
implementation, migrations, private integration tests, signing material, and
internal credentials remain private. This lab is a public educational and
reproducibility artifact for one database-level idea; it must not be described
as the private Guardian test suite.
