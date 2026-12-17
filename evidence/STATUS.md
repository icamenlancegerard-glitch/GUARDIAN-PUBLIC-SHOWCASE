# Evidence and Validation Status

**Public showcase checkpoint:** main commit `351b788870514371cc6460f5974dd07809d7c0ba`  
**Latest recorded public lab result:** 17/17 tests passed; PostgreSQL 16.16; Python 3.12.16.\n**Latest tested PR head:** `2415ca68487585d8eb05ff1befa33abbc3834660` (PR #11).

This file tracks the public repository's executable evidence. Private implementation evidence is summarized separately in [Test Evidence](TEST_EVIDENCE.md).

## Public PostgreSQL lab

- **Repository:** `icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE`
- **Main checkpoint:** `351b788870514371cc6460f5974dd07809d7c0ba`
- **Earlier tested PR head:** `bad7c712a9e800b4142f0821e8a1e3e0e2bb0a1a`
- **PostgreSQL:** 16.16 (`postgres:16.16-bookworm`)
- **Python:** 3.12.16
- **CI run #11:** [17-test run](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50027666407)
- **CI run #12:** [17-test repeatability run](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50028030444)\n- **CI run #14:** [17/17 passed on PR #11 head](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50030706921)
- **Result:** 17/17 tests passed in both recorded runs.

### Test inventory

| Test group | Count | Scope |
|---|---:|---|
| Atomic permit primitive | 7 | Single use, exact binding, expiry, rollback, client disconnect, lock contention, concurrent race |
| Database role boundary | 3 | Direct access denial and constrained function boundary |
| SECURITY DEFINER hardening | 7 | Schema control, function protection, temp-object shadowing, fixed search path, grants, role separation, default privileges |
| **Total** | **17** | Synthetic PostgreSQL lab |

The SECURITY DEFINER tests provision dedicated lab roles and schema in the disposable CI database. The application tests use a restricted login. The role-boundary toy table does not enable RLS.

## What the public evidence establishes

The recorded runs establish that the listed tests passed against the exact tested PR head, PostgreSQL image, and Python runtime. They provide reproducible evidence for the narrow behaviors named in the test inventory.

They do not test the private Guardian implementation and do not establish the complete authorization lifecycle.

## What is not established

- Production deployment or production readiness.
- Production key management, signing-key custody, or issuer authentication.
- RLS policy correctness in the public toy table.
- Resistance to database superusers, DBAs, compromised hosts, or compromised trust roots.
- Database-server crash recovery, storage failure, failover, or power loss.
- Provider delivery, provider-side idempotency, reconciliation, or exactly-once external effects.
- Universal prevention of unauthorized actions or independent security certification.

## Evidence publication standard

Every new result should record the exact commit, test command, runtime and database versions, pass/fail/skip totals, and the property actually exercised. Failed tests and known limitations must remain visible. Do not generalize a synthetic test result into a production guarantee.
