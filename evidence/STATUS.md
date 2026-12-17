# Public Showcase — Evidence and Validation Status

**Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE  
**Main checkpoint:** 351b788870514371cc6460f5974dd07809d7c0ba  
**Active product branch:** productize/public-developer-experience  
**Current PR:** [#11 — Productize the public developer evaluation experience](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/11)  
**Latest verified code head:** 3ef93faf311d662a97fa98192b49a21a666a99dd (PR remains open and unmerged)

## Latest CI result

- **Workflow run #?**: [28/28 tests passed; report outcome PASS](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50036194108)
- **Report artifact:** [Markdown + JSON evidence ZIP](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50035517992/artifacts/17107581747)
- **PostgreSQL:** 16.16 (postgres:16.16-bookworm)
- **Python:** 3.12.16
- **Runtime:** 8.395 seconds for 28 tests
- **Artifact retention:** 30 days from upload

This run compiled the package, examples, scripts, and tests; executed all 28 PostgreSQL-backed tests; generated report.md and report.json from actual unittest results; published the Markdown report in the Actions job summary; and uploaded both reports.

## What is included in the public reference implementation

The branch adds guardian-pg-gate 0.1.0, an installable Python package with:
- A PostgreSQL schema installer and separate NOLOGIN roles for table ownership, SECURITY DEFINER function ownership, permit issuance, and permit execution.
- issue_permit() for a credential restricted to permit issuance.
- consume_permit() for a credential restricted to the guarded PostgreSQL function.\n- revoke_permit() for issuer-only revocation of unconsumed permits.
- Deterministic Python JSON parameter hashing.
- Caller-controlled transactions; the package does not commit behind the caller's back.
- Separate issuer and executor examples using separate connection credentials.
- Separate issuer and executor examples using separate connection credentials.\n- A same-database example where permit consumption and the protected INSERT commit or roll back together.

## Test inventory

| Group | Tests | Coverage |
|---|---:|---|
| Atomic permit primitive | 7 | Replay, binding, expiry, rollback, client termination, lock contention, 12-process race |
| Existing database role boundary | 3 | Restricted app login, guarded function, direct table denial |
| SECURITY DEFINER hardening | 7 | Schema/function privileges, fixed search path, grants, role separation, shadowing |
| Installable package integration | 11 | Public API, binding, transaction rollback, issuer/executor separation, role configuration, digest, expiry, issuer-only revocation, function ACL/search_path, 12-process function race |
| **Total** | **28** | Synthetic PostgreSQL test environment |

## What this evidence establishes

The exact public branch revision passed the 28 listed assertions against PostgreSQL 16.16 and Python 3.12.16. The installable package's database function was exercised directly, including a 12-process race with exactly one accepted consumer. The report catalog is checked against discovered tests; missing or stale scenario entries fail the report.

## What is not established

- This public implementation does not test Guardian's private repository or complete authorization lifecycle.
- No Ed25519 permit signature verification, issuer identity authentication, or production key custody.
- No RLS policy correctness; the reference schema does not enable RLS.
- No resistance to database superusers, DBAs, compromised hosts, or compromised trust roots.
- No database-server crash recovery, storage failure, failover, or power-loss proof. Client-process termination is not server crash testing.
- No external provider delivery, provider-side idempotency, reconciliation, or exactly-once external effect.
- No production migration/operations readiness, monitoring, backup/restore validation, or independent security certification.

A passing run is evidence for the exact scenarios, code revision, database image, and runtime only. It is not a production-security guarantee.

## Repository state

- PR #11 is open and unmerged.
- Main remains unchanged.
- No private Guardian code was modified.
- No deployment was performed.
