# Public PostgreSQL CI Lab

## Purpose

This repository now contains a small, independently runnable PostgreSQL lab
for one narrow property: a conditional database update can make a permit
consumption operation single-use under concurrent requests.

The lab uses synthetic identifiers, a disposable PostgreSQL 16 service, and a
test-only database account. It does not connect to Guardian's private source
repository, payment providers, live accounts, or production data.

## Run in GitHub Actions

The workflow is:

`.github/workflows/public-postgres-permit-lab.yml`

It runs on pull requests and pushes to `main` when the lab files change, and
can also be started manually with `workflow_dispatch`. It requests only
`contents: read` and uses no repository secrets.

## Run locally

Requirements: Python 3.10+ and a disposable PostgreSQL 16 database.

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
- A transaction rollback leaves the permit unconsumed.
- Twelve independent processes racing for one permit produce one winner.

The central operation is one conditional `UPDATE ... WHERE consumed_at IS NULL
... RETURNING` statement. PostgreSQL row locking and predicate re-evaluation
make the update atomic for this test scenario.

## What this does NOT establish

This is a standalone database-primitive demonstration, **not a test of
Guardian's private implementation**. It does not test or establish:

- Ed25519 signature verification or key custody.
- Authentication of the issuer, adapter, worker, or human approver.
- Guardian's policy engine, API, application adapter, or full authorization
  lifecycle.
- Privilege separation, RLS, SECURITY DEFINER ownership, or resistance to a
  database administrator/superuser.
- Provider idempotency, real external delivery, reconciliation, or exactly-once
  effects.
- Production deployment security or independent security review.

A green CI run means only that these exact synthetic tests passed against the
recorded workflow revision and PostgreSQL image. It is not a Guardian security
certification or production-security claim.

## Relationship to Guardian

The public showcase remains a sanitized project repository. Guardian's
implementation, migrations, private integration tests, signing material, and
internal credentials remain private. This lab is a public educational and
reproducibility artifact for one database-level idea; it must not be described
as the private Guardian test suite.
