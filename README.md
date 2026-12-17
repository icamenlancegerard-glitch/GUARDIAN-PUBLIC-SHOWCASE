# Guardian

**AI can request. Guardian verifies. The protected system enforces.**

Guardian is an authorization and execution-enforcement architecture for AI agents that can initiate consequential actions.

The design separates an agent's ability to request an action from the protected system's authority to permit it. A model's confidence is not authorization. The final enforcement check belongs at the protected resource—not only in the application or tool that forwarded the request.

This repository includes an installable PostgreSQL permit-gate reference package, a runnable synthetic lab, adversarial regression tests, a working same-database example, and reproducible CI evidence.

## Start here

**Install the reference package**

```bash
python -m pip install "git+https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE.git"
```

For the repository checkout, use `python -m pip install -e .` and follow the [Quickstart](docs/QUICKSTART.md). The package provides a narrow PostgreSQL primitive—not a complete AI authorization service.

**Run the public PostgreSQL lab**

- [Quickstart](docs/QUICKSTART.md) — prerequisites and copy-paste commands.
- `docker compose up -d postgres` — start the disposable local database.
- [Public CI Lab](docs/PUBLIC_CI_LAB.md) — test design, database behavior, and local execution.
- [CI workflow history](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/workflows/457185769) — latest post-merge main push [run #74](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255) succeeded on 705c34da42e1540aa293f624ef8d696075edac7a: 29/29 lab tests passed on PostgreSQL 16.16 and Python 3.12.16; clean-room Git install, CLI/schema installation, protected synthetic action, and replay rejection also passed. [Download the Markdown + JSON report artifact](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50043591255/artifacts/17110072030). Earlier PR validation [run #72](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50042647524) is separate from this post-merge run.
- [Test report format](docs/PUBLIC_CI_LAB.md#test-reports) — each run publishes scenario-level Markdown and JSON evidence as a downloadable workflow artifact.
- [SECURITY DEFINER Hardening Kit](docs/SECURITY_DEFINER_HARDENING.md) — seven focused privilege-boundary probes.

The public lab is intentionally runnable without access to Guardian's private implementation. It demonstrates PostgreSQL primitives in an isolated synthetic environment; it is not a downloadable or deployable build of the private Guardian service.

## What the public lab exercises

| Area | Demonstrated behavior |
|---|---|
| Single-use consumption | One conditional database update consumes a permit once |
| Exact binding | Action, target, and parameter digest must match |
| Expiry | Expired permits are rejected, including after lock waiting |
| Revocation | The trusted issuer can revoke an unused permit; the executor cannot |
| Transaction behavior | Rollback leaves an uncommitted permit available |
| Concurrency | Independent processes race; only one consumption wins |
| Role separation | Issuer and executor are separated; executor cannot directly access permit or ledger tables |
| Direct-write denial | Executor direct ledger INSERT is rejected; hardening tests reject direct SELECT, INSERT, UPDATE, and DELETE against the protected test table |
| SECURITY DEFINER hardening | Schema privileges, function ownership, fixed search path, grants, temp-object shadowing, and role escalation are probed |

**Recorded public CI checkpoint:** main commit 705c34da42e1540aa293f624ef8d696075edac7a, post-merge push run #74, PostgreSQL 16.16, Python 3.12.16, 29/29 tests passed in 7.200 seconds. The separate clean-room installation and executable example smoke test also passed. These are synthetic reference-lab results, not evidence about the private Guardian implementation.

## How the architecture works

```text
AI AGENT / WORKFLOW
        |
        | proposes an action
        v
IDENTITY + EVIDENCE + POLICY
        |
        v
GUARDIAN VERIFICATION
        |
        +---- HOLD / REJECT
        |
        v
ACTION-BOUND AUTHORIZATION
        |
        v
PROTECTED RESOURCE CHECK
        |
        v
DATABASE / EXECUTOR
        |
        v
AUDIT + RECONCILIATION
```

The diagram describes the intended separation of responsibilities. It does not imply that every component is currently deployed as an integrated production service. In particular, the current public PostgreSQL lab is a standalone synthetic test harness, not the complete Guardian authorization lifecycle.

## Developer documentation

- [Python API guide](docs/PYTHON_API.md)
- [Installable package API](src/guardian_pg_gate/__init__.py)
- [Database schema and least-privilege roles](src/guardian_pg_gate/sql/install.sql)
- [Demo database setup](examples/setup_demo.sql)
- [Trusted issuer process](examples/issue_demo_permit.py)
- [Restricted executor process](examples/execute_demo_action.py)

- [Quickstart](docs/QUICKSTART.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Threat Model](docs/THREAT_MODEL.md)
- [Public PostgreSQL Lab](docs/PUBLIC_CI_LAB.md)
- [SECURITY DEFINER Hardening](docs/SECURITY_DEFINER_HARDENING.md)
- [Test Evidence](evidence/TEST_EVIDENCE.md)
- [Evidence Status](evidence/STATUS.md)
- [Research Workspace](research/README.md)

## Engineering boundaries

The public showcase does **not** establish:

- Production deployment or production readiness of Guardian.
- That the public lab tests Guardian's private implementation.
- Ed25519 verification, production key custody, or issuer authentication in the public lab.
- RLS policy correctness (the toy role-boundary table does not enable RLS).
- Resistance to PostgreSQL superusers, database administrators, compromised hosts, or compromised trust roots.
- Provider delivery, external idempotency, reconciliation, or exactly-once effects across third-party systems.
- Independent security certification or a universal guarantee against unauthorized actions.

A green test suite is evidence for the specific assertions exercised against the recorded revision and environment—not proof that all bypasses are impossible.

## Project boundary

The implementation repository remains private. This public repository contains only its own source, tests, documentation, and synthetic lab materials. It does not publish private Guardian source, migrations, signing keys, credentials, secrets, or internal logs.

## License

The Apache License 2.0 applies to the materials in this public repository. It does not publish or license the separate private implementation.
