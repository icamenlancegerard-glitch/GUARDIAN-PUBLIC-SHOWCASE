# Guardian — Test Evidence and Verification Status

**Evidence reviewed:** 2026-12-10  
**Implementation repository:** Private — `icamenlancegerard-glitch/the-guardian`  
**Public purpose:** Sanitized summary of test evidence. No private source code, credentials, keys, raw logs, or sensitive exploit instructions are included.

## 1. How to interpret this report

A passing test establishes only the behavior exercised by that test, against the exact revision and environment recorded below.

This report distinguishes:

- **Main-branch CI:** tests executed on the private repository's `main` branch.
- **Branch-only CI:** tests executed on a separate development branch, not merged into `main` at the audited checkpoint.
- **Offline/fake-provider tests:** tests of Guardian's local adapter behavior, not real provider behavior.
- **Unvalidated:** properties for which the reviewed evidence does not establish a passing result.

A successful CI run is not a production security certification or an independent third-party audit.

## 2. Current implementation checkpoint (2026-12-10)

Recorded from the private repository's pull-request and Actions history. Not independently re-run by a third party.

- **Repository:** `icamenlancegerard-glitch/the-guardian`
- **Main commit:** `6015f2868e17f9fad209da08024657337fad380b`
- **Merged work:** PR #183 (A+B), #185 (C), #186 (D), #187 (E: separated-authority bootstrap and hardening), #191 (explicit environment handling), #192 (login timing and termination handling), #193 (no plaintext role password in SQL), plus documentation and CI-configuration PRs #188, #189 and #190.

### Evidence per merged head (synthetic labs, PostgreSQL 16 and 18)

| Item | Tested head | Result recorded before merge |
|---|---|---|
| PR #187 (E) | `a14b989d226882ae1543551085993d826977e62a` | 15/15 checks successful; S3 concurrency, tamper and evidence steps reported all expectations met on PostgreSQL 16 and 18; 83 lab tests per PostgreSQL version |
| PR #192 | `70c3a4098780dc2ec42905f18a14acd8e64ec1bc` | 15/15 checks successful |
| PR #193 | `6cd2601b708b31af9bc0929d2d0c7903e842936f` | 15/15 checks successful; the merged `main` tree was identical to the tested head's tree |

After the merge of #187 (commit `6810b409198845cf7f4c13cf3643e3c570d8306b`) the lab workflows and Guardian Tests were run on `main`: 6 of 6 successful. After the merge of #190 (`b13db7154da47f40a4addafb3e40262718f98fa0`) the five push-triggered workflows were successful.

### What changed since the 2026-12-08 snapshot

- The real-PostgreSQL session-kill fault-injection scenarios that the earlier snapshot listed as local-only have been pushed and run in CI. The first CI run failed because of a wrong expectation in the test itself (not in the code under test); it was corrected in a test-only change and then passed. They kill the lock-holding session at one chosen point (between the lock-ownership check and the cleanup) and check that no process without the lock changes database state.
- Additional scenarios cover failures inside each privileged window, termination during installation, refusal of ambient connection settings, tamper detection after installation, and a server-log check that no plaintext role password appears (with a positive control).

### Current limitations (do not omit when citing this report)

- **The latest `main` commit has no post-merge CI result.** The five GitHub Actions runs are recorded as failures, but job steps and logs are unavailable to establish why. The cause is therefore unverified; do not label this a billing failure or a code failure without further evidence. The merged content was tested before merge.
- Fault injection is placed at chosen points; it does not cover every possible timing. A hard kill (SIGKILL) during installation is not handled by the cleanup.
- Installation is fresh-install only. PostgreSQL 17 and managed-platform role layouts (for example a hosted PostgreSQL service) were not tested.
- Handling of the installation credential after install is an open design decision.
- Further hardening items remain open and are tracked privately; an operation-status lookup for lost responses after a committed action is a design draft only.
- All reviews so far were AI-assisted. No human security review or independent audit has been performed.
- Everything is synthetic-lab evidence. No deployment, live system, real money or customer data is involved.

---

## 3. Historical main-branch CI checkpoint — superseded by the current checkpoint above

This section preserves an earlier evidence snapshot. It is not the current `main` status. The current `main` checkpoint and its later PostgreSQL test results are recorded in Section 2.

**Historical main commit:** `639714f747029847cec2ec4aa5e72f33403abe04`

**Workflow:** `Guardian Tests`  
**Workflow file:** `.github/workflows/guardian-tests.yml`  
**Run:** Private repository workflow run #929 (not publicly accessible from this showcase)  
**Run ID:** `46563679622`  
**Result:** Success

The main workflow's `test` job completed the repository test discovery command:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

**Recorded result: 817 tests passed.**

The same workflow run also reported successful completion of these separate jobs:

- Phase 1 multi-process PostgreSQL registry lab
- Phase 1C D3-B restore and freshness lab
- Phase 1D D3-C final-boundary fence lab
- D3-G3a-1 guarded PostgreSQL dispatch lab
- API oversized-body regression stress tests

These are separate validation areas. Their success does not mean every Guardian component is deployed together or that every security boundary is production-ready.

## 4. MCP authorization bridge

**Status: Implemented and covered by passing main-branch tests.**

Relevant test files:

- `tests/test_guardian_mcp_core_bridge.py`
- `tests/test_guardian_mcp_server.py`
- `tests/test_guardian_mcp_service.py`
- `tests/test_guardian_mcp_schemas.py`
- `tests/test_guardian_mcp_workload_identity.py`
- `tests/test_guardian_mcp_workload_service.py`

The tests cover behavior including:

- Registered action metadata reaching Guardian policy evaluation.
- Unknown actions and resource/parameter substitutions being rejected.
- Caller-supplied authority fields being rejected.
- Workload identity validation and revocation checks.
- The MCP server exposing the authorization request tool.
- Missing or insufficient authority resulting in `HOLD`.

**Important boundary:** the current MCP request path is policy-oriented and deliberately returns `HOLD`. The MCP service does not issue a permit or execute a protected action. A verified workload identity is not, by itself, action authorization.

The MCP-1A implementation documentation also explicitly excludes permit issuance, atomic permit consumption, action execution, and external side effects.

## 5. Universal Action Permits

**Status: Implemented and covered by passing main-branch tests.**

Relevant files:

- `guardian_mcp/universal_permit.py`
- `tests/test_guardian_mcp_universal_permit.py`

The tests exercise:

- Ed25519 permit signing and verification.
- Binding of tenant, principal, action, resource, parameter digest, executor, and policy context.
- Audience and validity-window checks.
- Signing-key and issuer-authorization revocation.
- Issuer-scope substitution and signature-tampering rejection.
- Read-only verification behavior.

The permit implementation uses in-process key and issuer registries in this prototype. The tests do not establish production KMS integration, a distributed trust registry, or permission to dispatch an external action.

## 6. Local single-use permit redemption

**Status: Implemented and covered by passing main-branch tests.**

Relevant files:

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

**Scope limitation:** this is a local SQLite redemption primitive. It is not the PostgreSQL synthetic banking executor and does not, by itself, demonstrate a real external action.

## 7. Historical PostgreSQL tenant-isolation and ticket-redemption branch evidence

**Historical status at the `639714f` comparison checkpoint: passing branch-specific PostgreSQL CI; not merged into that historical `main` checkpoint.** This section documents the earlier `b8a4f8a` branch experiment. It must not be read as the current main-branch status; see Section 2 for the later merged and branch-only checkpoints.

Development branch:

`security/close-direct-ledger-write-bypass`

Branch commit:

`b8a4f8ac003b5160cd7af405695d2b9e70aebaf6`

At the comparison checkpoint, this branch was 27 commits ahead of `main`. Its results must therefore be described as branch-only evidence.

**Workflow:** `Hosted Executor PostgreSQL Lab`  
**Workflow file:** `.github/workflows/hosted-executor-postgres-lab.yml`  
**Run:** Private repository workflow run #53 (not publicly accessible from this showcase)  
**Run ID:** `46892476483`  
**Result:** Success  
**Recorded test result:** 58 PostgreSQL-backed tests passed.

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

### Precise cryptographic boundary

The redemption service verifies the original Ed25519 permit using trust records accessed through a separate read-only database identity.

PostgreSQL does **not** independently verify Ed25519 signatures in this design. The database verifies a short-lived HMAC attestation and checks the ticket's authorization bindings before performing the atomic redemption operation.

The documented residual trust boundary remains important:

- A compromised redemption service holding the attestation key can create an attestation for forged claims.
- A database superuser, migration owner, or DBA remains privileged.
- The lab does not establish immunity from privileged administrators or host compromise.

The branch's passing tests demonstrate the tested synthetic configuration, not universal bypass resistance.

**Main-branch distinction:** the audited `main` README at `639714f` still records the hosted executor direct-write finding as open. The branch-only remediation must not be presented as already merged into `main`.

## 8. Stripe adapter and recovery tests

**Status: Offline/fake-provider regression tests pass in main CI. Real Stripe test-mode integration is not established.**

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

Therefore:

- Offline Stripe-adapter regression coverage: **PASS**
- Real Stripe test-mode API integration: **NOT ESTABLISHED / NOT RUN**
- Live Stripe payment execution: **NOT TESTED**
- Provider-authoritative terminal-outcome proof: **NOT ESTABLISHED**

No real payment, live Stripe credential, or deployed Stripe webhook delivery is claimed.

## 9. In progress or unvalidated

The reviewed evidence does not establish:

- A production deployment of Guardian.
- Protection of live financial accounts or real customer data.
- A production-grade distributed key-management or trust-registry system.
- Independent process, host, or hardware isolation for every component.
- PostgreSQL's ability to verify Ed25519 signatures directly.
- Resistance to a compromised redemption service, database superuser, migration owner, or host administrator.
- Real Stripe test-mode API integration or live provider execution.
- Universal exactly-once execution across arbitrary external providers.
- A completed independent third-party security audit.
- That branch-only PostgreSQL remediation is already part of `main`.

Human approval identity and authority, key custody, deployment trust, and provider-specific guarantees remain separate trust and verification requirements.

## 10. Evidence conclusion

The following summary preserves the historical `639714f` and `b8a4f8a` evidence below; for current implementation and validation status, use Section 2 above.

The private repository contains working implementation and passing automated tests for several concrete components, including MCP request/policy handling, signed universal permits, local single-use redemption, offline Stripe adapter recovery behavior, and a separate PostgreSQL-backed synthetic execution lab.

The evidence must be read with its branch boundaries:

- Main-branch results are tied to `639714f747029847cec2ec4aa5e72f33403abe04`.
- PostgreSQL hosted-executor remediation results are tied to branch commit `b8a4f8ac003b5160cd7af405695d2b9e70aebaf6`.

These results support technical evaluation of the tested prototype components. They do not establish production readiness, a universal security guarantee, or independent certification.


---

## Public showcase PostgreSQL CI lab — separate synthetic evidence (2026-12-17)

This is a separate, public, standalone test harness. It does not import or test
the private Guardian implementation.

- **Repository:** `icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE`
- **Main checkpoint:** `351b788870514371cc6460f5974dd07809d7c0ba`
- **Earlier tested PR head:** `bad7c712a9e800b4142f0821e8a1e3e0e2bb0a1a`
- **PostgreSQL:** 16.16 (`postgres:16.16-bookworm`)
- **Python:** 3.12.16
- **CI run #11:** [17/17 passed](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50027666407)
- **CI run #12:** [17/17 passed](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50028030444)
- **CI run #14:** [17/17 passed on PR #11 head `2415ca68487585d8eb05ff1befa33abbc3834660`](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50030706921)

The 17 tests are grouped as follows:

| Group | Tests | Scope |
|---|---:|---|
| Atomic permit primitive | 7 | One-time consumption, replay and exact binding, expiry, rollback, client disconnect, lock contention, concurrent race |
| Database role boundary | 3 | Restricted application role and guarded database function |
| SECURITY DEFINER hardening | 7 | Schema privileges, function protection, temp-object shadowing, fixed search path, grants, role separation, default privileges |
| **Total** | **17** | Synthetic PostgreSQL lab |

The role-boundary toy table does not enable RLS. The SIGKILL scenario terminates
the client process, not the PostgreSQL server. These tests do not establish
database-server crash recovery, storage-failure recovery, failover, or power-loss
behavior.

These public results are distinct from all private-repository results. They do
not validate private Guardian source, Ed25519 verification, key custody, the
full authorization lifecycle, provider behavior, exactly-once external
effects, or production security.

For local reproduction, see [Quickstart](../docs/QUICKSTART.md) and
[Public CI Lab](../docs/PUBLIC_CI_LAB.md). For the full adversarial test guide,
see [Reproduction and Adversarial Test Guide](../docs/REVIEW_CHALLENGE.md).


## Public showcase — installable PostgreSQL permit gate (2026-12-17)

This public repository now contains a small installable PostgreSQL reference implementation, separate from the private Guardian implementation.

- **Package:** guardian-pg-gate 0.1.0
- **Repository:** icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE
- **PR:** #11; open and unmerged.
- **Verified code head:** d287fd9892d4a12a1c5dcd320ce1bef27314e06e
- **CI run:** [29/29 tests passed; report outcome PASS](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50037010408)
- **Report artifact:** [Markdown and JSON report](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/50036194108/artifacts/17106632587)
- **Environment:** PostgreSQL 16.16; Python 3.12.16.
- **Execution time:** 7.165 seconds for 29 tests.
- **Artifact retention:** 30 days.

The package exposes issue_permit(), consume_permit(), revoke_permit(), and parameters_sha256(). It installs separate NOLOGIN roles for table ownership, SECURITY DEFINER function ownership, permit issuance, and permit execution. The executor role cannot directly read or modify the permit table; it can invoke the narrowly granted database function. The issuer can create and revoke unconsumed permits but cannot alter their action, target, parameter digest, or consumed state. Issuer and executor sample processes use separate credentials.

The tests include first-use/replay rejection, exact action/target/parameter binding, expiry, rollback behavior, issuer/executor privilege separation, issuer-only revocation, function owner/search_path/PUBLIC EXECUTE checks, and a 12-process concurrent race against the packaged database function. A separate example demonstrates that permit consumption and a protected PostgreSQL INSERT share one transaction and therefore roll back together.

**Boundaries:** this is a reference primitive, not the full Guardian service. It does not establish Ed25519 signature verification, issuer identity authentication, RLS correctness, production key custody, protection against DBAs/superusers/host compromise, server crash recovery, provider idempotency, exactly-once external effects, production readiness, or independent certification. External side effects are not atomic with this PostgreSQL transaction.
