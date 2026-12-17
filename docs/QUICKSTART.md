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

Using Docker:

```bash
docker run --name guardian-public-postgres \
  -e POSTGRES_DB=guardian_public_lab \
  -e POSTGRES_USER=guardian_lab \
  -e POSTGRES_PASSWORD=disposable-ci-only \
  -p 5432:5432 -d postgres:16.16-bookworm
```

Wait until PostgreSQL is ready:

```bash
docker exec guardian-public-postgres pg_isready -U guardian_lab -d guardian_public_lab
```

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
python -m unittest discover -s tests/public_postgres_lab -p 'test_*.py' -v
```

Expected recorded CI baseline: **17 tests**. Your local result may differ by PostgreSQL build, operating system, or runtime; preserve the full output and environment details when reporting a difference.

## 6. Clean up

```bash
docker rm -f guardian-public-postgres
deactivate
```

## Run the same suite in GitHub Actions

Open the repository's Actions tab, select **Public PostgreSQL Permit Primitive Lab**, and use **Run workflow**. The workflow uses a disposable PostgreSQL 16.16 service, Python 3.12.16, pinned test dependencies, read-only repository permission, and no repository secrets.

## What this quickstart runs

This runs only the public synthetic PostgreSQL lab. It does not install or launch Guardian's private implementation, connect to live providers, or execute real-world actions. See [Public CI Lab](PUBLIC_CI_LAB.md) for the exact test scope and [Evidence Status](../evidence/STATUS.md) for recorded results.
