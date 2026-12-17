# Guardian — An Authorization and Execution-Enforcement Architecture for AI Agents

**AI can request. Guardian verifies. The protected system enforces.**

Guardian is an engineering project developing an authorization and execution-enforcement architecture for AI agents and systems capable of consequential actions.

Its central security principle is simple:

> An AI model may propose an action. Its confidence must never become the authority to approve or execute that action.

Guardian explores a boundary between an AI agent's ability to request an operation and the protected system's authority to carry it out. Identity, evidence, policy, authorization, and execution are treated as distinct concerns. The system that owns the protected resource must enforce the authorization boundary—not merely trust an upstream application response.

This public repository is a sanitized project showcase. The implementation repository remains private.

> **Evidence snapshot (2026-12-10):** The private implementation's current `main` checkpoint is `6015f2868e17f9fad209da08024657337fad380b`. The separated-authority bootstrap (PR #187) and the follow-up hardening PRs #191, #192 and #193 are merged. Each merged head passed its PostgreSQL 16 and 18 synthetic-lab CI before merge, but the latest `main` commit has **no post-merge CI result** (the runs are recorded as failures, but job steps and logs are unavailable, so the cause is not independently verified). This is a research prototype: not deployed, not independently audited, not production-ready. See [current Test Evidence](evidence/TEST_EVIDENCE.md) and [Evidence Status](evidence/STATUS.md).

## Why Guardian exists

AI agents increasingly interact with business systems, databases, APIs, payment providers, and workflow platforms. These integrations raise a fundamental question:

**How can an AI agent request a consequential action without gaining the authority to approve or execute that action on its own?**

A model's output can be useful, persuasive, or highly confident and still be wrong, manipulated, incomplete, or outside its permitted scope. An application that simply trusts the model—or treats a successful tool call as proof of authorization—creates an authority boundary that may be too weak.

Guardian investigates a different design:

- An agent or workflow proposes an action with context.
- Identity and evidence are evaluated.
- Policy determines whether the request may progress.
- Guardian verifies the exact authorization scope.
- A protected system independently checks the authorization before changing protected state.
- The outcome is recorded and reconciled.

The objective is not to make the AI more trusted. It is to make the protected execution path less dependent on trusting the AI.

## High-level architecture

```text
AI AGENT / HUMAN / WORKFLOW
             |
             | proposed action + context
             v
      IDENTITY & EVIDENCE
             |
             v
       POLICY / RISK
             |
             v
    GUARDIAN VERIFICATION
             |
        +----+----+
        |         |
        v         v
       HOLD    AUTHORIZED
                  |
                  v
          ACTION-BOUND PERMIT
                  |
                  v
       PROTECTED SYSTEM CHECK
                  |
                  v
       DATABASE / EXECUTOR
                  |
                  v
          AUDIT & RECONCILIATION
```

This is a conceptual architecture, not a claim that every box is deployed as a separate process or that every integration is production-ready. The current MCP request path, for example, deliberately returns `HOLD`; it does not issue a permit or execute a protected action.

## Implemented and tested components

The private development repository contains working implementations and automated test coverage for several components. The evidence below separates main-branch CI from branch-only validation and offline provider tests.

### 1. MCP authorization bridge

**Evidence status:** Implemented and covered by passing main-branch tests.

Relevant test files:

- `tests/test_guardian_mcp_core_bridge.py`
- `tests/test_guardian_mcp_server.py`
- `tests/test_guardian_mcp_service.py`
- `tests/test_guardian_mcp_schemas.py`
- `tests/test_guardian_mcp_workload_identity.py`
- `tests/test_guardian_mcp_workload_service.py`

The tests cover behavior including:

- Registered action metadata reaching Guardian policy evaluation.
- Unknown actions and resource or parameter substitutions being rejected.
- Caller-supplied authority fields being rejected.
- Workload identity validation and revocation checks.
- The MCP server exposing the authorization request tool.
- Missing or insufficient authority resulting in `HOLD`.

**Execution boundary:** The current MCP request path is policy-oriented and deliberately returns `HOLD`. The MCP service does not issue a permit or execute a protected action. A verified workload identity is not, by itself, action authorization.

The MCP-1A implementation documentation also explicitly excludes permit issuance, atomic permit consumption, action execution, and external side effects. This should not be described as a completed MCP execution proxy.

### 2. Universal Action Permits

**Evidence status:** Implemented and covered by passing main-branch tests.

Relevant implementation and test files:

- `guardian_mcp/universal_permit.py`
- `tests/test_guardian_mcp_universal_permit.py`

The tests exercise:

- Ed25519 permit signing and verification.
- Binding of tenant, principal, action, resource, parameter digest, executor, and policy context.
- Audience and validity-window checks.
- Signing-key and issuer-authorization revocation.
- Issuer-scope substitution and signature-tampering rejection.
- Read-only verification behavior.

The purpose of action binding is to prevent a permission for one actor, action, target, executor, or parameter set from being treated as permission for a different operation.

**Prototype limitation:** The permit implementation uses in-process key and issuer registries. The tests do not establish production key-management (KMS) integration, a distributed trust registry, or permission to dispatch an external action.

### 3. Local single-use permit redemption

**Evidence status:** Implemented and covered by passing main-branch tests.

Relevant implementation and test files:

- `guardian_mcp/redemption_store.py`
- `tests/test_guardian_mcp_redemption_store.py`

The SQLite-backed redemption tests cover:

- First valid redemption and audit recording.
- Repeated submission of an already redeemed permit.
- Concurrent redemption through independent store instances.
- Separate-process redemption races.
- Persistence across store reopening.
- Lost commit acknowledgement and replay resolution.
- Expired, revoked, invalid-signature, and unavailable-store cases.

**Scope limitation:** This is a local SQLite redemption primitive. It is not the PostgreSQL synthetic banking executor and does not, by itself, demonstrate a real external action.

### 4. PostgreSQL tenant isolation and database-enforced ticket redemption

**Evidence status:** The results described in this section are a historical, revision-specific snapshot (2026-12-07) from a development branch. They are superseded by the PostgreSQL 16 and 18 lab results in the [current Test Evidence](evidence/TEST_EVIDENCE.md); do not read this section as the current `main` status.

Development branch:

`security/close-direct-ledger-write-bypass`

Branch commit:

`b8a4f8ac003b5160cd7af405695d2b9e70aebaf6`

At the comparison checkpoint, this branch was 27 commits ahead of `main`. Its results are branch-only evidence and must not be represented as already merged into the audited main branch.

**Workflow:** `Hosted Executor PostgreSQL Lab`  
**Workflow file:** `.github/workflows/hosted-executor-postgres-lab.yml`  
**Run:** Private repository workflow run #53 (not publicly accessible from this showcase)  
**Run ID:** `46892476483`  
**Result:** Success — 58 PostgreSQL-backed tests passed.

Relevant test file:

- `tests/integration/hosted_executor_lab/test_postgres_enforcement.py`

Relevant migrations in the tested branch:

- `migrations/hosted_executor/0006_database_enforced_ticket_redemption.sql`
- `migrations/hosted_executor/0007_independent_redemption_permit_verification.sql`
- `migrations/hosted_executor/0008_redemption_attestation.sql`

Selected passing test cases include:

- `test_database_rls_isolates_tenants_and_ignores_spoofed_guc`
- `test_known_bypass_runtime_db_role_is_denied_without_side_effects`
- `test_concurrent_redemptions_of_one_ticket_apply_exactly_once`
- `test_compromised_verifier_cannot_redeem_fabricated_ticket_without_valid_signature`
- `test_ticket_must_match_independently_verified_permit_claims`
- `test_valid_signed_permit_applies_exactly_one_synthetic_transfer`
- `test_executor_has_only_the_redemption_database_entry_point`
- `test_redemption_verifier_has_read_only_trust_access_only`

The lab uses disposable PostgreSQL and synthetic accounts. The tests exercise tenant isolation, direct-write denial, ticket binding, replay prevention, role separation, and the authorized synthetic transfer path.

#### Cryptographic and trust boundary

The redemption service verifies the original Ed25519 permit using trust records accessed through a separate read-only database identity.

PostgreSQL does **not** independently verify Ed25519 signatures in this design. The database verifies a short-lived HMAC attestation and checks the ticket's authorization bindings before performing the atomic redemption operation.

The residual trust boundaries remain material:

- A compromised redemption service holding the attestation key can create an attestation for forged claims.
- A database superuser, migration owner, or DBA remains privileged.
- The lab does not establish immunity from privileged administrators or host compromise.

The passing tests demonstrate the tested synthetic configuration, not universal bypass resistance.

**Main-branch distinction:** At the audited `639714f` checkpoint, the main-branch README still recorded the hosted executor direct-write finding as open. The branch-only remediation must not be presented as already merged into that main checkpoint.

### 5. Stripe adapter and recovery tests

**Evidence status:** Offline/fake-provider regression tests pass in main CI. Real Stripe test-mode integration is not established.

Relevant main-branch test files:

- `tests/test_stripe_provider_redelivery_contract.py`
- `tests/test_stripe_persistent_restart.py`
- `tests/test_stripe_phase10_3_runner_gate.py`
- `tests/test_stripe_attempt_lease_policy.py`

The main-branch `Guardian Tests` run includes passing tests for local adapter behavior such as:

- Lost create response and same-key replay.
- Persistent journal recovery across process restart.
- Crash-injection recovery behavior.
- Rejection of unsafe duplicate attempts.
- Unknown outcomes remaining unresolved rather than being treated as proof of failure.
- Fake-provider idempotency and parameter consistency.

The test module `tests/test_stripe_provider_redelivery_contract.py` explicitly uses `FakeStripeGateway` and does not call Stripe.

The Phase 10.3 plan, `validation/phase10_3_testmode_integration/PHASE10_3_PLAN.md`, records that the networked Stripe test-mode integration was not run in the reviewed implementation. The runner is configured for offline fake-gateway testing, and its network path is disabled for that review.

| Validation area | Evidence status |
|---|---|
| Offline Stripe-adapter regression coverage | **PASS** |
| Real Stripe test-mode API integration | **NOT ESTABLISHED / NOT RUN** |
| Live Stripe payment execution | **NOT TESTED** |
| Provider-authoritative terminal-outcome proof | **NOT ESTABLISHED** |

No real payment, live Stripe credential, or deployed Stripe webhook delivery is claimed.

## CI verification checkpoints

The following are historical, revision-specific checkpoints from the evidence review dated 2026-12-07.

### Main branch

- **Commit:** `639714f747029847cec2ec4aa5e72f33403abe04`
- **Workflow:** `Guardian Tests`
- **Workflow file:** `.github/workflows/guardian-tests.yml`
- **Run ID:** `46563679622`
- **Result:** Success
- **Recorded test result:** 817 tests passed
- **Run:** Private repository workflow run #929 (not publicly accessible from this showcase)

The main workflow's test job ran:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

The same workflow run also reported successful completion of separate jobs:

- Phase 1 multi-process PostgreSQL registry lab
- Phase 1C D3-B restore and freshness lab
- Phase 1D D3-C final-boundary fence lab
- D3-G3a-1 guarded PostgreSQL dispatch lab
- API oversized-body regression stress tests

These are separate validation areas. Their success does not mean every Guardian component is deployed together or that every security boundary is production-ready.

### Separate PostgreSQL security branch (historical, 2026-12-07)

- **Branch:** `security/close-direct-ledger-write-bypass`
- **Commit:** `b8a4f8ac003b5160cd7af405695d2b9e70aebaf6`
- **Workflow:** `Hosted Executor PostgreSQL Lab`
- **Workflow file:** `.github/workflows/hosted-executor-postgres-lab.yml`
- **Run ID:** `46892476483`
- **Result:** Success
- **Recorded test result:** 58 PostgreSQL-backed tests passed
- **Run:** Private repository workflow run #53 (not publicly accessible from this showcase)

This was branch-only evidence at the audited checkpoint, not a main-branch result. It is historical and superseded by the current Test Evidence.

## Scope, limitations, and unvalidated properties

The reviewed evidence supports evaluation of specific prototype components. It does **not** establish:

- A production deployment of Guardian.
- Protection of live financial accounts or real customer data.
- Production readiness or certification.
- A completed independent third-party security audit.
- Universal prevention of unauthorized actions.
- A production-grade distributed key-management or trust-registry system.
- Independent process, host, or hardware isolation for every component.
- PostgreSQL's ability to verify Ed25519 signatures directly.
- Resistance to a compromised redemption service, database superuser, migration owner, or host administrator.
- Real Stripe test-mode API integration or live provider execution.
- Universal exactly-once execution across arbitrary external providers.
- That the historical 2026-12-07 branch-only results describe the current `main`; use the current Test Evidence for the present checkpoint.

Human approval identity and authority, key custody, deployment trust, and provider-specific guarantees remain separate trust and verification requirements.

The project distinguishes four different claims:

1. **Implemented:** code exists in a specified revision.
2. **Tested:** a test exercises a defined behavior.
3. **CI-verified:** a named workflow passed on an exact commit and environment.
4. **Deployed/production-validated:** the system is running in a real target environment and has been independently verified there.

The evidence presented here supports selected implementation, testing, and CI-verification claims. It does not establish production deployment or production validation.

## Design principles

- **No authority from confidence:** model output is a proposal, not permission.
- **Exact action binding:** permissions should bind the intended actor, action, immutable target, executor, exact parameters, and validity period.
- **Fail closed:** missing, expired, revoked, mismatched, or uncertain authority should stop progression.
- **Replay resistance:** one-time claims and transaction boundaries should prevent repeated execution.
- **Independent enforcement:** the protected system must enforce the authorization boundary.
- **Least privilege:** components should receive only the authority needed for their specific role.
- **Evidence over claims:** every security statement should identify the exact test, revision, and environment supporting it.
- **Trust boundaries stay explicit:** privileged administrators, key custody, verifier compromise, and deployment control must not be hidden behind broad security claims.

## Research Workspace

The public research workspace records related work, a proposed research gap, and a reproducible evaluation protocol. These are preliminary materials, not claims of established novelty or independent validation.

- [Research index](research/README.md)
- [Prior-art matrix](research/PRIOR_ART_MATRIX.md)
- [Research gap and contribution hypothesis](research/RESEARCH_GAP.md)
- [Experimental protocol](research/EXPERIMENTAL_PROTOCOL.md)

## Intended audience

Guardian is intended for technical discussion and evaluation with people working on:

- AI agent and MCP security
- Authorization and execution enforcement
- Identity and credential systems
- PostgreSQL security and transaction boundaries
- Human approval and policy governance
- Adversarial testing and security architecture

Any pilot, integration, or commercial evaluation would require a separately scoped technical review and deployment-specific verification.

## Public showcase and implementation boundary

This repository is the public project showcase. It is separate from the private implementation repository.

Public documentation describes the architecture, threat model, and selected verification evidence without publishing private source code, migrations, signing keys, credentials, secrets, or raw internal logs.

For the detailed test inventory and verification notes, see [Test Evidence](evidence/TEST_EVIDENCE.md). For supporting design context, see [Architecture](docs/ARCHITECTURE.md) and [Threat Model](docs/THREAT_MODEL.md). A standalone, synthetic PostgreSQL permit-consumption lab is documented in [Public CI Lab](docs/PUBLIC_CI_LAB.md). The [PostgreSQL SECURITY DEFINER Hardening Test Kit](docs/SECURITY_DEFINER_HARDENING.md) adds adversarial probes for schema privileges, function ownership, temporary-object shadowing, grants, and role escalation. Passing CI validates only the exact synthetic tests, not Guardian's private implementation or production security. Reviewers can reproduce and challenge the published claims using the [Independent Review Challenge](docs/REVIEW_CHALLENGE.md).

## Licensing

This repository includes an Apache License 2.0 file. The license applies to materials distributed in this public repository, subject to its terms. It does not publish or license the separate private implementation.

## Contact and collaboration

For public technical questions, open a GitHub Issue or Discussion in this repository, where those features are enabled.

For confidential security or commercial inquiries, request the maintainer's dedicated inquiry channel through the [GitHub profile](https://github.com/icamenlancegerard-glitch). Do not post credentials, private implementation details, or sensitive vulnerability reports in public Issues.

No sale, acquisition, or licensing terms are implied by this showcase.
