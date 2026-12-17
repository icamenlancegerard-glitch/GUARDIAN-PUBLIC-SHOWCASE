# Public PostgreSQL Lab — Reproduction and Adversarial Review Challenge

## Purpose

This is an invitation to independently falsify a narrow PostgreSQL reference implementation. The repository is a synthetic public lab; it does not import or test Guardian's private implementation.

Please focus on concrete bypasses and test defects—not endorsements, product feedback, or assumptions that a green CI run is a security certification.

## Exact reproducible checkpoint

- **Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE
- **Main commit:** 705c34da42e1540aa293f624ef8d696075edac7a
- **Post-merge CI:** [run #74 — success](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255)
- **Environment:** PostgreSQL 16.16; Python 3.12.16
- **Result:** 29/29 lab tests passed; 7.200 seconds.
- **Clean-room package smoke test:** passed on the same main commit.
- **Report artifact:** [Markdown + JSON](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255/artifacts/17110072030)

For setup, use the [Quickstart](QUICKSTART.md) and [Public CI Lab](PUBLIC_CI_LAB.md). The CI workflow creates a disposable PostgreSQL service and synthetic credentials.

## Core question

**Can a restricted executor cause a protected database effect without using the narrowly authorized action function, or alter the authorization state directly?**

The intended boundary is deliberately narrow:

1. A trusted issuer creates a permit.
2. The executor receives no direct table privileges on the permit store or protected synthetic ledger.
3. The executor can call one fixed-action SECURITY DEFINER function.
4. That function validates the parameter digest, consumes the matching unexpired/unrevoked permit, and writes the synthetic ledger effect in the same PostgreSQL transaction.
5. Reusing the consumed permit is rejected.

This is a database primitive demonstration, not a complete AI authorization service.

## Existing adversarial coverage

- tests/public_postgres_lab/test_atomic_permit.py — atomic first-use/replay, binding, expiry, rollback, lock-wait expiry, and concurrent-consumer behavior.
- tests/public_postgres_lab/test_public_package.py — package API, issuer/executor separation, protected synthetic action, direct executor ledger INSERT denial, narrow function grants, and transactional effect.
- tests/public_postgres_lab/test_role_boundary.py — restricted application role cannot directly read or update its synthetic permit table.
- tests/public_postgres_lab/test_security_definer_hardening.py — direct SELECT, INSERT, UPDATE, and DELETE denial plus schema/function ownership, grants, temporary-object shadowing, and role escalation probes.

The package executor's direct ledger INSERT check and the separate four-operation hardening test use different synthetic schemas/roles. Please preserve that distinction when reporting results.

## Questions for reviewers

1. Can the executor reach the ledger or permit data through an untested privilege, ownership, role-membership, or schema path?
2. Can the executor bypass the fixed action function through another callable function, inherited privilege, PUBLIC grant, or object-resolution behavior?
3. Does the SECURITY DEFINER function remain safe under the actual owner attributes, fixed search path, schema qualification, and default privileges?
4. Are there transaction, isolation-level, lock-wait, rollback, or concurrent-call cases where a protected effect occurs without a durable one-time permit consumption—or vice versa?
5. Can malformed parameters, digest confusion, duplicate references, or unexpected SQL values create an effect that the test suite does not anticipate?
6. Are the tests independent of order, repeatable after partial setup, and capable of detecting a deliberately weakened grant?
7. Does the clean-room install test fetch the exact source revision from the pull request's head repository, including when the PR originates from a public fork? The workflow now selects the PR head repository and SHA rather than assuming the commit exists in the base repository.

## Known limits — explicitly out of scope

- Guardian's private schema, roles, migrations, keys, policy engine, APIs, and deployment.
- Ed25519 signature verification, issuer identity authentication, or production key custody in this public lab.
- RLS policy correctness; the public reference schema does not enable RLS.
- PostgreSQL superuser/DBA, host, operating-system, migration-pipeline, or trust-root compromise.
- PostgreSQL server crash recovery, storage failure, failover, or power-loss behavior.
- External provider delivery, provider idempotency, reconciliation, or exactly-once effects across third-party systems.
- Production deployment readiness, certification, or universal bypass resistance.

A green run means only that the listed assertions passed against the exact code, runtime, and PostgreSQL version. It does not establish that every bypass is impossible.

## Report a reproducible finding

Open a [repository issue](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/issues/new) and include:

- Exact commit SHA and PostgreSQL version.
- The smallest reproduction or failing test.
- Expected behavior versus observed behavior.
- Sanitized logs and relevant SQL.
- Whether the finding is a code flaw, a test flaw, a PostgreSQL behavior, or an out-of-scope assumption.

Do not include credentials, private Guardian source, private logs, production data, or third-party secrets.