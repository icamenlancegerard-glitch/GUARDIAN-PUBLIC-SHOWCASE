# PostgreSQL SECURITY DEFINER Hardening Test Kit

## Purpose

A small, reusable adversarial test suite for a synthetic PostgreSQL
`SECURITY DEFINER` execution boundary. It is intended to help developers test
whether a restricted application role can bypass a protected function through
schema privileges, function ownership, temporary-object shadowing, grants, or
role membership.

This is a standalone public lab. It does not import, inspect, or test Guardian's
private implementation.

## Environment

- PostgreSQL: 16.16 (the current public CI image)
- Python: 3.12.16
- Driver: `psycopg[binary]==3.2.6`
- Database: disposable CI service only
- Application login: the existing restricted `guardian_lab_app` role
- Separate non-login function-owner and table-owner roles

The tests create a dedicated `guardian_hardening_lab` schema and dedicated
owner roles. They must only be run against a disposable database. The GitHub
Actions workflow provisions that database for each run and uses no production
credentials or repository secrets.

## Attack probes and expected outcomes

| Probe | Attempt | Expected outcome |
|---|---|---|
| Schema CREATE | Create an object in the protected schema as the app role | PostgreSQL denies it |
| Function replacement | CREATE OR REPLACE, DROP, or ALTER OWNER on the protected function | PostgreSQL denies it |
| Temporary-object shadowing | Create a temporary `permits` table with a matching permit ID | The function still updates only the schema-qualified protected table |
| PUBLIC grant | Inspect function ACL for PUBLIC EXECUTE | No PUBLIC EXECUTE grant |
| Direct table access | SELECT, INSERT, UPDATE, or DELETE as the app role | PostgreSQL denies it |
| Role escalation | Assume either owner role or inherit membership | PostgreSQL denies it; no membership exists |
| Function configuration | Inspect SECURITY DEFINER and configured search_path | SECURITY DEFINER is enabled and search_path is fixed |
| Default privileges | Inspect function-owner defaults for PUBLIC EXECUTE | No PUBLIC EXECUTE default grant |

## What a passing run means

A passing run means these exact tests observed the expected behavior against
the recorded PostgreSQL image and code revision. It does not prove that every
SECURITY DEFINER function is safe, that all possible SQL paths have been
covered, or that the tested configuration is suitable for production.

## Known limitations

- PostgreSQL 16 is the only version in the current CI matrix.
- The suite tests one small PL/pgSQL function and a synthetic table.
- It does not test malicious or compromised database superusers, operating
  system administrators, migration pipelines, or CI runner compromise.
- It does not establish RLS policy correctness; the toy table does not enable
  RLS.
- It does not test dynamic SQL, untrusted extension code, unsafe operators,
  casts, helper functions, or every object-resolution edge case.
- It does not test Guardian's private schema, migrations, roles, APIs, keys,
  policy engine, or deployment.
- It does not establish provider idempotency, external delivery, reconciliation,
  exactly-once external effects, or production readiness.
- Search-path safety is context-dependent. The function in this lab uses a
  fixed path and schema-qualifies its table reference; reviewers should still
  inspect every object reference in any real function.

## Run locally

Use the same disposable PostgreSQL database variables as
[the public CI lab](PUBLIC_CI_LAB.md):

```bash
python -m pip install -r tests/public_postgres_lab/requirements.txt
export PG_DSN='postgresql://USER:PASSWORD@HOST:5432/DATABASE'
export PG_APP_DSN='postgresql://APP_USER:PASSWORD@HOST:5432/DATABASE'
python -m unittest tests.public_postgres_lab.test_security_definer_hardening -v
```

The admin DSN must be able to create and drop the dedicated lab roles and
schema. The app DSN must authenticate as the restricted `guardian_lab_app`
login configured by the existing role-boundary lab. The public CI workflow
provisions both.

## Independent review

Please try to falsify the tests rather than treating a green run as a security
stamp. Useful review questions:

- Can the app role reach the protected table through any privilege path not
  covered here?
- Can a different object-resolution path influence the function?
- Are the ACL and default-privilege assertions correct for PostgreSQL 16?
- Are there setup, cleanup, or test-order assumptions?
- Can the tests pass while the function is configured unsafely?

Report the exact commit, PostgreSQL version, reproduction, expected behavior,
observed behavior, and sanitized logs in a public issue. Do not include private
Guardian source, credentials, or production data.
