# Public Showcase — Evidence and Validation Status

**Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE  
**Main branch:** `main`  
**Current main commit:** `1333a3ae9fb6dfae5e7dfac0375e6689f058c367`  
**PR #11:** [merged](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/11)  
**Baseline date:** 2026-12-17

## Post-merge CI result

- **Workflow:** Public PostgreSQL Permit Primitive Lab
- **Run:** [#64 — successful](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50037656300)
- **Report artifact:** [Markdown + JSON report ZIP](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50037656300/artifacts/17106837869)
- **PostgreSQL:** 16.16
- **Python:** 3.12.16
- **Runtime:** 8.2267 seconds
- **Results:** 29 passed, 0 failed, 0 errors, 0 skipped
- **Scenario catalog:** all 29 discovered tests mapped; no stale catalog entries

The run is attached to the merged `main` commit above. The uploaded report records that exact commit, runtime versions, duration, per-scenario expected and actual outcomes, and limitations. The CI job also completed compile checks, report publication, artifact upload, and container cleanup.

## Product surface now present

PR #11 added the installable `guardian-pg-gate` 0.1.0 reference package and the developer evaluation experience:

- Product-first README and copy/paste quickstart.
- Docker Compose PostgreSQL 16 lab.
- CLI schema installer and Python API for issuing, consuming, and revoking permits.
- Separate issuer and executor roles and example processes.
- Same-database transaction example.
- 29-scenario test inventory and generated Markdown/JSON report.
- CI job summary and downloadable report artifact.
- Python API, architecture, threat-model, and adversarial reproduction documentation.

## What the current evidence establishes

The exact merged revision passed the 29 catalogued assertions against PostgreSQL 16.16 and Python 3.12.16. The tested package path includes first-use/replay rejection, action/target/parameter binding, expiry, transaction rollback, issuer/executor separation, issuer-only revocation, SECURITY DEFINER configuration, and a 12-client race with one accepted consumer.

## What is not established

- This public package does not test the private Guardian repository or its complete authorization lifecycle.
- No Ed25519 permit signature verification, issuer identity authentication, or production key custody.
- No RLS policy correctness; the reference schema does not enable RLS.
- No resistance to PostgreSQL superusers, DBAs, compromised hosts, or compromised trust roots.
- No PostgreSQL server crash recovery, storage-failure recovery, failover, or power-loss proof. Client-process termination is not server crash testing.
- No external provider delivery, provider-side idempotency, reconciliation, or exactly-once external effect.
- No production migration/operations readiness, monitoring, backup/restore validation, or independent security certification.

A passing test suite is evidence only for the assertions exercised against the exact code revision and environment. It is not a production-security guarantee.

## Repository state at this checkpoint

- PR #11 is merged into `main`.
- Post-merge CI run #64 is successful.
- Private Guardian repository was not modified.
- No deployment was performed.
