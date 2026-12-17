# Public Showcase — Evidence and Validation Status

**Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE  
**Main branch:** `main`  
**Last verified main revision:** `103bd6b9181552b047e72789eae0911c7ef14425`  
**PR #11:** [merged](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/11)  
**PR #12:** [merged](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/12)  
**Baseline date:** 2026-12-17

## Last verified main revision and CI evidence

- **Last verified main revision:** `103bd6b9181552b047e72789eae0911c7ef14425`
- **PR #12:** merged by squash merge.
- **Latest validation:** [workflow run #67 — success](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50038447672)
- **Tested PR merge ref:** `a76e79b2f5303529f49dbdbefca08fd07d196411`
- **Report artifact:** [Markdown + JSON](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50038447672/artifacts/17108146279)
- **Result:** 29 passed, 0 failed, 0 errors, 0 skipped; 7.2378 seconds.

Run #67 was triggered by the pull-request event and tested PR #12's merge ref before squash merge. The subsequent post-merge push run #68 succeeded on exact main commit `103bd6b`. [Run #68](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50040099027) completed the PostgreSQL lab job and report artifact upload. Its scenario-level counts and runtime have not been independently inspected here; use the linked artifact before quoting them. The phrase “last verified” describes this evidence checkpoint, not a promise that the branch head cannot advance.

## Historical PR #11 post-merge CI result

- **Workflow:** Public PostgreSQL Permit Primitive Lab
- **Run:** [#64 — successful](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50037656300)
- **Report artifact:** [Markdown + JSON report ZIP](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50037656300/artifacts/17106837869)
- **PostgreSQL:** 16.16
- **Python:** 3.12.16
- **Runtime:** 8.2267 seconds
- **Results:** 29 passed, 0 failed, 0 errors, 0 skipped
- **Scenario catalog:** all 29 discovered tests mapped; no stale catalog entries

Run #64 is historical evidence for PR #11's merged revision `1333a3a`. It is superseded as the latest validation by PR #12 run #67; do not attribute run #64 to current `main` commit `103bd6b`.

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
- Post-merge CI run #68 on `103bd6b` is successful; run #64 is historical evidence.
- Private Guardian repository was not modified.
- No deployment was performed.


## Current limitations

The successful PR #12 validation covers the documented public lab assertions only. It is not a production-security guarantee, does not test the private Guardian repository, and does not establish exactly-once external effects or independent certification. A post-merge push-triggered CI run (#68) has been observed and succeeded for commit `103bd6b`.
