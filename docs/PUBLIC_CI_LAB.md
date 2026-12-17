# Public PostgreSQL CI Lab

## Purpose

This repository contains a runnable synthetic PostgreSQL lab for a narrow enforcement property: a conditional database update can make permit consumption single-use under concurrent requests, while a restricted application role reaches protected state only through a constrained database function.

The lab uses synthetic identifiers, disposable PostgreSQL 16.16, Python 3.12.16, and test-only database roles. The GitHub Actions workflow pins its actions to full commit SHAs, requests only `contents: read`, and uses no repository secrets. It does not connect to Guardian's private source repository, payment providers, live accounts, or production data.

## Installable reference implementation

This repository now includes `guardian-pg-gate`, a small Python package implementing the PostgreSQL single-use permit primitive as a developer-facing API. Install it with `python -m pip install -e .`. The `guardian-pg-gate install` command installs the schema and creates four restricted NOLOGIN group roles. Use a database administrator only for installation; provision separate LOGIN roles and grant them `guardian_gate_issuer` or `guardian_gate_executor`. Never give the executor the issuer role.

The Python API exposes `issue_permit(conn, ...)`, `consume_permit(conn, ...)`, `revoke_permit(conn, ...)`, and `parameters_sha256(...)`. See the [Python API guide](PYTHON_API.md) for installation, role provisioning, return values, and transaction semantics. The issuer can revoke an unused permit; the executor cannot revoke or issue permits. Both issue and consume operations leave transaction control to the caller. The executor can call only the resource-specific protected SECURITY DEFINER function and has no direct table privileges or EXECUTE on the low-level consume function. The protected function calls the low-level consume primitive under its function-owner role before performing the protected write. Parameter hashing uses deterministic Python JSON serialization; it is not RFC 8785 and is not claimed to be automatically cross-language compatible. The public API refuses to issue already-expired permits, while the database checks expiry against its own clock at consumption time.

See the separate [issuer](../examples/issue_demo_permit.py) and [executor](../examples/execute_demo_action.py) processes plus [demo table setup](../examples/setup_demo.sql). The issuer and executor receive different credentials. Permit consumption and the protected database write share one PostgreSQL transaction, so both commit or roll back together. This does not make external API calls or provider effects atomic.

## Run it

Follow the copy-paste [Quickstart](QUICKSTART.md). The disposable local database is defined in `compose.yaml` and starts with `docker compose up -d postgres`. Or run the suite in GitHub Actions:

- Workflow: `.github/workflows/public-postgres-permit-lab.yml`
- Trigger: pull request, relevant push to `main`, or manual `workflow_dispatch`
- Runtime: Python 3.12.16
- Database: `postgres:16.16-bookworm`
- Test command: `python scripts/run_public_lab.py --output-dir artifacts/public-lab-report`
- Reports: `artifacts/public-lab-report/report.md` and `report.json`

After the 29-scenario lab, CI creates a separate fresh virtual environment and installs the package from the exact Git source revision under test. It then checks the installed CLI, installs the schema into a second disposable database, provisions separate issuer and executor logins, runs the documented issuer and protected-executor examples, verifies the synthetic ledger write, and confirms replay rejection. This is a repeatable package-install and example smoke test; it is not a production deployment test.

## Test coverage

The tests are grouped into four areas:

- **Atomic permit primitive (7):** first consumption, replay rejection, exact action/target/parameter binding, expiry, explicit rollback, client-process SIGKILL before commit, expiry during row-lock contention, and a 12-process race.
- **Database role boundary (3):** restricted application access through a guarded function and denial of direct access to the toy permit table.
- **Installable package integration (12):** public API first-use/replay, exact binding, same-transaction rollback, executor role boundary, restricted group roles, deterministic parameter hashing, expiry, issuer-only revocation, function ACL/search_path, and a 12-process race through the installed function.
- **SECURITY DEFINER hardening (7):** protected schema privileges, function replacement/drop/ownership denial, temporary-object shadowing, fixed search path and grants, direct table privilege denial, owner-role separation, and default privilege behavior.

The current suite contains 29 tests across the original 17 PostgreSQL primitive and hardening scenarios plus twelve package integration scenarios.

The central operation is one conditional `UPDATE ... WHERE consumed_at IS NULL ... RETURNING` statement. PostgreSQL row locking and predicate re-evaluation make the update atomic for the tested scenario. The lock-contention test checks that the expiry predicate is evaluated against the database clock after a blocked update resumes.

The SIGKILL test kills the client process, not the PostgreSQL server. It checks that after PostgreSQL observes the lost client connection, the uncommitted transaction is rolled back. It is not a database-server crash, storage-failure, failover, or power-loss test.

The role-boundary demonstration uses a separate restricted application login. The function owner and table owner are distinct non-login, non-superuser roles. The app role receives schema USAGE and function EXECUTE, but no direct table privileges.

## Test reports

The standard-library runner maps every discovered test to a stable scenario ID and records the threat, expected outcome, actual result, status, and duration. It validates that the test catalog and discovered tests match; an unmapped test or stale catalog entry fails the run.

Each run writes a Markdown report for people and a JSON report for automation. GitHub Actions publishes the Markdown report in the job summary and uploads both files as the `public-postgres-lab-report` artifact (30-day retention), including when tests fail after report generation. A report records the commit, Python version, PostgreSQL server version, duration, test counts, and explicit limitations. A `PASS` applies only to the listed synthetic scenarios.

## Security boundaries

This is a standalone PostgreSQL reference implementation and synthetic integration lab, **not a test of Guardian's private implementation**. It does not test or establish:

- Ed25519 signature verification, issuer authentication, or key custody.
- Authentication of the issuer, adapter, worker, or human approver.
- Guardian's policy engine, API, application adapter, or full authorization lifecycle.
- Guardian's private privilege separation, RLS policy correctness, SECURITY DEFINER implementation, or resistance to a database administrator/superuser.
- Provider idempotency, real external delivery, reconciliation, or exactly-once effects.
- Atomicity between this database and external systems.
- Production migration operations, backup/restore, failover, monitoring, or operational readiness.
- Production deployment security or certification.

The toy role-boundary table does not enable RLS. The tests do not establish RLS policy correctness or resistance to a database administrator. A green CI run means only that the exact synthetic tests passed against the recorded workflow revision, runtime, and database image.

## Relationship to Guardian

The public showcase is a developer evaluation surface for selected architecture ideas and database-level enforcement primitives. Guardian's full implementation, migrations, private integration tests, signing material, and internal credentials remain private. Do not describe this lab as the private Guardian test suite or as a deployable release of the full Guardian service.
