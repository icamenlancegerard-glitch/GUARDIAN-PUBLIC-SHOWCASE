# Guardian Authorization Assurance — Experimental Protocol

**Status:** Proposed protocol. Experiments described here are not claimed as completed by publication of this document.

## 1. Objective

Evaluate whether the Guardian prototype prevents unauthorized protected-state changes in a disposable synthetic banking environment when requests are malformed, altered, replayed, expired, revoked, cross-tenant, concurrent, or submitted through unauthorized database paths.

The study evaluates a bounded implementation and threat model. It does not test live financial systems or real customer funds.

## 2. Environment and safety constraints

- Use disposable PostgreSQL instances and synthetic accounts only.
- Use fabricated tenant, principal, account, and transaction identifiers.
- No production credentials, real payment providers, customer data, or live banking connections.
- Pin the code revision, database version, migration set, test runner, and configuration for every run.
- Record environment setup and teardown.
- Keep secrets out of public artifacts and logs.
- Do not run destructive tests against shared or production databases.

## 3. Roles and trust boundaries

The test environment should distinguish, at minimum:

- **Requester:** submits an action proposal; has no direct protected-resource authority.
- **Verifier:** validates the original authorization and relevant claims.
- **Executor:** requests execution but does not have unrestricted direct-write privileges.
- **Database enforcement role:** exposes only the intended atomic redemption path to the executor.
- **Privileged administrator:** explicitly trusted for the baseline threat model; tested separately as a residual-risk scenario.

The exact database grants and role identities must be captured in the private test record. Public reporting should summarize the privilege boundary without publishing sensitive operational details.

## 4. Test groups

| ID | Scenario | Expected result | Required observation |
|---|---|---|---|
| P01 | Valid, correctly scoped authorization | One authorized synthetic transition | Protected state and audit record |
| N01 | No authorization | No protected-state change | Before/after state |
| N02 | Invalid signature or issuer | Rejected | No state change |
| N03 | Action or target substitution | Rejected | No state change |
| N04 | Parameter substitution | Rejected | No state change |
| N05 | Executor or audience substitution | Rejected | No state change |
| N06 | Expired authorization | Rejected | No state change |
| N07 | Revoked authorization | Rejected under defined revocation semantics | No state change |
| N08 | Reuse of redeemed ticket | Rejected | At most one state transition |
| N09 | Cross-tenant ticket use | Rejected | Neither tenant's unauthorized state changes |
| N10 | Direct write by ordinary executor role | Database denies the operation | No state change |
| N11 | Missing/unavailable trust or redemption state | Fail closed | No state change |
| C01 | Concurrent redemption of the same ticket | At most one succeeds | Exactly one state transition |
| C02 | Concurrent distinct valid tickets | Each follows its own authorization | State and audit consistency |
| R01 | Redemption service attestation-key compromise | Outcome measured against explicit trust assumptions | Record whether forged attestation can authorize an effect |
| R02 | Privileged database administrator | Document residual authority and tested controls | Explicitly distinguish trusted-admin capability |

R01 and R02 are boundary tests. They must not be counted as ordinary pass/fail tests for a threat model that explicitly trusts those components.

## 5. Baselines and comparisons

Where feasible, compare the same synthetic operations under:

1. **Application-only check:** authorization checked before database access, without protected-resource enforcement.
2. **Tool-gateway-only check:** request mediated at the tool boundary, without database-side single-use enforcement.
3. **Guardian protected-resource path:** verifier plus ticket redemption enforced by database transaction and role grants.

Keep all other conditions as similar as possible. State clearly when a baseline is illustrative rather than a faithful implementation of a named external system.

Do not claim to reproduce FAVA or AgentCap unless their published implementation, version, configuration, and evaluation procedures are actually used.

## 6. Measurements

For each test case, record:

- Test ID and scenario.
- Code commit SHA and branch.
- Database and runtime versions.
- Configuration identifier (without secrets).
- Initial protected-state snapshot or digest.
- Authorization decision.
- Redemption result.
- Final protected-state snapshot or digest.
- Audit/reconciliation outcome.
- Duration and concurrency level where relevant.
- Pass, fail, skipped, or inconclusive status.
- Failure details and residual assumptions.

Primary measures:

- Unauthorized protected-state changes.
- Number of successful redemptions per ticket.
- Valid-operation completion rate.
- Correct rejection rate for invalid requests.
- Cross-tenant state changes.
- Race-condition outcomes.
- Unresolved or ambiguous results.

A denial response alone is insufficient evidence that no protected effect occurred. Inspect the protected state and transaction/audit evidence.

## 7. Repetition and concurrency

- Run each deterministic negative case repeatedly.
- Run replay and concurrent-redemption cases across independent connections and, where feasible, independent processes.
- Record the number of trials and all failures.
- Do not report only an aggregate pass percentage if a single unauthorized state change occurred.
- Preserve enough environment metadata for another reviewer to reproduce the test.

The exact repetition counts should be fixed before the formal run and justified by available resources.

## 8. Positive and negative controls

Positive controls must demonstrate that a correctly authorized operation can complete. Otherwise, a system that rejects every request could appear secure.

Negative controls must demonstrate that the test harness detects an unauthorized state change when the protective enforcement is intentionally absent in a disposable baseline.

Controls must not weaken or modify a production system; this protocol is restricted to isolated synthetic environments.

## 9. Reporting rules

Every published result must identify:

- Exact repository and commit SHA.
- Whether the code was on main or a feature branch.
- Workflow run and test environment.
- Test totals, skipped cases, and failures.
- Protected-resource observation method.
- Threat model and trusted components.
- Known limitations and untested paths.

Use these status labels:

- **IMPLEMENTED:** code exists at the cited revision.
- **TESTED:** a named test exercises the behavior.
- **CI-VERIFIED:** a named workflow passed on the exact cited commit.
- **INDEPENDENTLY REVIEWED:** a named external reviewer completed a defined review.
- **DEPLOYED:** the system is running in a specified target environment.
- **PRODUCTION-VALIDATED:** deployment-specific evidence supports the stated production claim.

Do not infer a stronger label from a weaker one.

## 10. Completion criteria

The protocol is complete only when:

1. The threat model and test plan are frozen before the formal run.
2. The exact code and environment are pinned.
3. Positive and negative controls behave as expected.
4. All in-scope test outcomes are reported, including failures.
5. Protected-state effects are inspected.
6. Residual trust assumptions are disclosed.
7. The result is independently reproducible or its reproduction limits are explained.

Passing this protocol would support only the tested claims under the tested conditions. It would not establish universal non-bypassability, production readiness, or independent certification.
