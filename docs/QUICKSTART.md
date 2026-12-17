# Quickstart

Run the public PostgreSQL lab locally against a disposable PostgreSQL database.

## Requirements

- Git
- Python 3.12.x
- Docker Engine with Docker Compose **or** an existing disposable PostgreSQL 16 database
- A shell with environment-variable support

Do not point this lab at a production or shared database. The tests create and drop lab tables, schemas, and roles.

## 1. Get the code

```bash
git clone https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE.git
cd GUARDIAN-PUBLIC-SHOWCASE
```

## 2. Start disposable PostgreSQL 16

The repository includes a minimal Docker Compose service with a health check and no persistent volume:

```bash
docker compose up -d postgres
docker compose ps
```

Wait until the service reports `healthy`. The database is exposed only on localhost at port 5432. If that port is already in use, stop the conflicting service before continuing.

## 3. Install the pinned test dependency

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --disable-pip-version-check -e .
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

## 4. Install the permit gate schema

The schema installer creates the `guardian_gate` schema, a permit table, and four restricted NOLOGIN group roles. Run it only against a dedicated database using a database administrator account:

```bash
export PG_DSN='postgresql://postgres:YOUR_PASSWORD@localhost:5432/guardian_public_lab'
guardian-pg-gate install
```

Provision separate login roles for your trusted issuer and executor services, then grant the matching group role. Do not give the executor the issuer role:

```sql
CREATE ROLE my_permit_issuer LOGIN;
GRANT guardian_gate_issuer TO my_permit_issuer;
CREATE ROLE my_action_executor LOGIN;
GRANT guardian_gate_executor TO my_action_executor;
-- Set each login password securely with your database's credential process.
```

The examples use separate processes and credentials. The issuer never receives the executor credential, and the executor never receives the issuer or administrator credential. Keep the administrator DSN out of application processes.

After installing the schema and creating the two login roles above, set `PG_ISSUER_DSN` and `PG_EXECUTOR_DSN` to their respective connection strings (with passwords supplied securely). Prepare the synthetic ledger table as administrator, then issue and consume a permit:

```bash
export PG_ISSUER_DSN='postgresql://my_permit_issuer:ISSUER_SECRET@localhost:5432/guardian_public_lab'
export PG_EXECUTOR_DSN='postgresql://my_action_executor:EXECUTOR_SECRET@localhost:5432/guardian_public_lab'
psql "$PG_DSN" -v ON_ERROR_STOP=1 -f examples/setup_demo.sql
python examples/issue_demo_permit.py  # copy the printed UUID
PERMIT_ID='PASTE_PRINTED_UUID' python examples/execute_demo_action.py
```

The executor can insert into the demo ledger only after the PostgreSQL function accepts the exact action, target, parameter digest, expiry, and unused state. The permit update and ledger insert share one database transaction.

## 5. Configure the disposable test database

```bash
export PG_DSN='postgresql://guardian_lab:disposable-ci-only@localhost:5432/guardian_public_lab'
export PG_APP_DSN='postgresql://guardian_lab_app:disposable-app-only@localhost:5432/guardian_public_lab'
```

The test fixtures create the restricted lab application role and the dedicated SECURITY DEFINER test roles. These credentials are disposable test-only values; never reuse them.

## 6. Run all public PostgreSQL tests

```bash
python scripts/run_public_lab.py --output-dir artifacts/public-lab-report
```

The runner prints the test output and writes `artifacts/public-lab-report/report.md` plus `report.json`. The JSON includes per-scenario status, expected and actual outcomes, runtime metadata, and explicit scope limitations. Expected recorded baseline: **28 tests**. Your local result may differ by PostgreSQL build, operating system, or runtime.

## 7. Clean up

```bash
docker compose down
deactivate
```

## Run the same suite in GitHub Actions

Open the repository's Actions tab, select **Public PostgreSQL Permit Primitive Lab**, and use **Run workflow**. The workflow uses a disposable PostgreSQL 16.16 service, Python 3.12.16, pinned test dependencies, read-only repository permission, and no repository secrets.

## What this quickstart runs

This runs the public synthetic PostgreSQL lab and integration tests for the installable `guardian-pg-gate` reference package. The example writes only to a synthetic local database; it does not connect to live providers or execute real-world actions. The package is a narrow database primitive, not Guardian's private implementation or a complete production authorization service. See [Python API](PYTHON_API.md) for function contracts and transaction semantics, and [Public CI Lab](PUBLIC_CI_LAB.md) for the exact test scope and [Evidence Status](../evidence/STATUS.md) for recorded results.
