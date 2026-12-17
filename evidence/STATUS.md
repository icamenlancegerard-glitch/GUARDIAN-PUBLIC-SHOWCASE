# Public Showcase — Evidence and Validation Status

**Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE  
**Main branch:** main  
**Last verified main revision:** 705c34da42e1540aa293f624ef8d696075edac7a  
**Latest post-merge validation:** [run #74 — success](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255)  
**Baseline date:** 2026-12-17

## Latest main revision and CI evidence

- **Main commit:** 705c34da42e1540aa293f624ef8d696075edac7a
- **PR #13:** [merged](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/13); documentation/evidence correction.
- **PR #14:** [merged](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/pull/14); clean-room Git installation and executable package smoke test.
- **PR #14 validation:** [run #72 — success](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50042647524) on PR head 49b44f3be073acf13e1c850f6f3db896d2e469ba.
- **Post-merge validation:** [run #74 — success](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255) on exact main commit 705c34da42e1540aa293f624ef8d696075edac7a.
- **Environment:** PostgreSQL 16.16; Python 3.12.16.
- **Lab result:** 29 passed, 0 failed, 0 errors, 0 skipped; 7.200 seconds.
- **Clean-room smoke test:** fresh virtual environment; package installed from the exact Git source revision; CLI version and schema installation; separate issuer/executor login roles; synthetic protected action succeeded; exactly one ledger row verified; replay rejected.
- **Report artifact:** [Markdown + JSON](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255/artifacts/17110072030).
- **Artifact SHA-256:** 4e803cc30472f4d723978c2ee579e834e67c1fda1da03d1270fa9e230ba80b22.

Run #74 was a push-triggered workflow on the merged main commit, not a pull-request validation. Its job completed successfully, including all 29 lab tests, clean-room package installation, the synthetic protected-action example, replay rejection, report publication, and artifact upload. The separate PR #14 run #72 also passed before merge.

## Direct-write and role-boundary evidence already present

The reviewer concern about missing executor direct-write tests was already addressed in the merged code at this checkpoint; no duplicate test was added.

- tests/public_postgres_lab/test_public_package.py — test_executor_role_cannot_access_tables_and_uses_protected_action attempts a direct ledger INSERT as guardian_gate_executor and expects PostgreSQL InsufficientPrivilege; it then exercises the authorized protected-action function.
- The same file's test_protected_action_function_has_fixed_search_path_and_narrow_grants checks that the executor has no direct ledger INSERT privilege and that the protected function has the expected owner, SECURITY DEFINER setting, fixed search path, and narrow grants.
- tests/public_postgres_lab/test_security_definer_hardening.py — test_application_role_has_no_direct_table_privileges probes direct SELECT, INSERT, UPDATE, and DELETE denial against its synthetic protected table.
- Run #74's PostgreSQL log records the expected permission-denied responses for direct ledger insertion and the hardening probes; the test suite completed successfully.

**Important scope distinction:** direct INSERT against the synthetic ledger is explicitly tested for the package executor. The four-operation SELECT/INSERT/UPDATE/DELETE probe is a separate synthetic hardening schema and role. Neither is a test of private Guardian's schema or a deployed production database.

## Product surface

The public repository contains an installable guardian-pg-gate reference package, a synthetic PostgreSQL lab, a same-database protected-action example, adversarial tests, and CI-generated Markdown/JSON evidence. It is intentionally separate from the private Guardian implementation.

## What the current evidence establishes

The exact merged public revision passed 29 catalogued assertions against PostgreSQL 16.16 and Python 3.12.16. The clean-room path also installed the package from the exact Git revision and successfully ran the issuer/executor example, verified one synthetic ledger effect, and rejected replay. The tested package path includes first-use/replay rejection, action/target/parameter binding, expiry, rollback, issuer/executor separation, issuer-only revocation, SECURITY DEFINER configuration, and a 12-client race with one accepted consumer.

## What is not established

- This public package does not test the private Guardian repository or its complete authorization lifecycle.
- No Ed25519 permit signature verification, issuer identity authentication, or production key custody in this public lab.
- No RLS policy correctness; the reference schema does not enable RLS.
- No resistance to PostgreSQL superusers, DBAs, compromised hosts, or compromised trust roots.
- No PostgreSQL server crash recovery, storage-failure recovery, failover, or power-loss proof. Client-process termination is not server crash testing.
- No external provider delivery, provider-side idempotency, reconciliation, or exactly-once external effect.
- No production migration/operations readiness, monitoring, backup/restore validation, or independent security certification.

A passing test suite is evidence only for the assertions exercised against the exact code revision and environment. It is not a production-security guarantee.

## Repository state at this checkpoint

- PRs #11, #12, #13, and #14 are merged into main.
- Post-merge push run #74 on 705c34d is successful.
- No new package behavior was added in this evidence refresh.
- Private Guardian was not modified.
- No deployment was performed.

## Current limitations

The successful run #74 covers the documented public lab assertions and clean-room smoke test only. It does not test the private Guardian repository, establish production security, or prove exactly-once external effects or independent certification. The synthetic direct-write denial probes cover the roles, schemas, and operations explicitly described above; they are not a proof against every database privilege path or privileged administrator.