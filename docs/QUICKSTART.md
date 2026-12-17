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
python -m pip install --disable-pip-version-check -r tests/public_postgres_lab/requirements.txt
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

## 4. Configure the disposable database

```bash
export PG_DSN='postgresql://guardian_lab:disposable-ci-only@localhost:5432/guardian_public_lab'
export PG_APP_DSN='postgresql://guardian_lab_app:disposable-app-only@localhost:5432/guardian_public_lab'
```

The test fixtures create the restricted lab application role and the dedicated SECURITY DEFINER test roles. These credentials are disposable test-only values; never reuse them.

## 5. Run all public PostgreSQL tests

```bash
python scripts/run_public_lab.py --output-dir artifacts/public-lab-report
```

The runner prints the test output and writes `artifacts/public-lab-report/report.md` plus `report.json`. The JSON includes per-scenario status, expected and actual outcomes, runtime metadata, and explicit scope limitations. Expected recorded baseline: **17 tests**. Your local result may differ by PostgreSQL build, operating system, or runtime.

## 6. Clean up

```bash
docker compose down
deactivate
```

## Run the same suite in GitHub Actions

Open the repository's Actions tab, select **Public PostgreSQL Permit Primitive Lab**, and use **Run workflow**. The workflow uses a disposable PostgreSQL 16.16 service, Python 3.12.16, pinned test dependencies, read-only repository permission, and no repository secrets.

## What this quickstart runs

This runs only the public synthetic PostgreSQL lab. It does not install or launch Guardian's private implementation, connect to live providers, or execute real-world actions. See [Public CI Lab](PUBLIC_CI_LAB.md) for the exact test scope and [Evidence Status](../evidence/STATUS.md) for recorded results.
