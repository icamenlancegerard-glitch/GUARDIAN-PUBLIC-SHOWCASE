# Evidence and Validation Status

**Public repository main checkpoint:** `351b788870514371cc6460f5974dd07809d7c0ba`  
**Current productization branch:** `productize/public-developer-experience`  
**Latest verified PR head:** `12121fef0bd852341f99dc7de07dde1a3b07f430` (PR #11; open, not merged)

## Latest public PostgreSQL lab result

- **CI run #25:** [17/17 tests passed; structured report pipeline passed](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50032711841)
- **Report artifact:** [Markdown + JSON report ZIP](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50032711841/artifacts/17103264631)
- **Artifact retention:** 30 days from upload
- **PostgreSQL:** 16.16 (`postgres:16.16-bookworm`)
- **Python:** 3.12.16
- **Report outcome:** `PASS`
- **Report runner commit:** `298a463fd369a74a2766727c7e9eae9a18639610`; the workflow-history commit `12121fef` reran the same suite and report pipeline successfully.

The CI run records 17 passing tests, generates `report.md` and `report.json`, publishes the Markdown report in the Actions job summary, and uploads both files as an artifact. The report includes stable scenario IDs, threat descriptions, expected outcomes, actual status, duration, commit/runtime/database metadata, and explicit scope limitations.

## Test inventory

| Test group | Count | Scope |
|---|---:|---|
| Atomic permit primitive | 7 | Single use, exact binding, expiry, rollback, client-process termination, lock contention, concurrent race |
| Database role boundary | 3 | Restricted application login, guarded function, direct table-access denial |
| SECURITY DEFINER hardening | 7 | Schema control, function tampering, temporary-object shadowing, fixed search path, grants, role separation, default privileges |
| **Total** | **17** | Synthetic PostgreSQL lab |

## What the public evidence establishes

The recorded workflow demonstrates that the listed assertions passed against the exact tested public-repository revision, PostgreSQL image, and Python runtime. The structured report is generated from actual unittest results; the scenario catalog is checked against discovered tests, and mismatches fail the run.

## What is not established

- The public lab does not test Guardian's private implementation.
- Production deployment or production readiness.
- Ed25519 signature verification, production key custody, or issuer authentication.
- RLS policy correctness (the toy role-boundary table does not enable RLS).
- Resistance to PostgreSQL superusers, DBAs, compromised hosts, or compromised trust roots.
- Database-server crash recovery, storage failure, failover, or power loss. The SIGKILL test kills a client process only.
- Provider delivery, provider-side idempotency, reconciliation, or exactly-once external effects.
- Universal prevention of unauthorized actions or independent security certification.

## Evidence publication standard

Every result must identify the exact commit, runtime and database versions, test counts, and the property actually exercised. Failed tests and known limitations remain visible. A passing synthetic test must never be generalized into a production guarantee.
