# Prior-Art Matrix: Guardian, FAVA, AgentCap, and Authorization Assurance

**Review date:** 2026-12-08 (prior-art review; Guardian checkpoint refreshed 2026-12-10)  
**Status:** Preliminary desk review. Not a systematic literature review and not a novelty determination.

## 1. Why these works matter

Guardian sits at the intersection of AI-agent security, authorization, capability systems, runtime enforcement, and protected-resource integrity. Two recent primary research papers are especially relevant:

- **FAVA — Formal Authorization for Verified Agents with Evidence-Backed Permission Graphs** (arXiv:2607.27267, 2026-07-29).
- **AgentCap — Capability-Based Runtime Authorization for Secure LLM Agent Execution** (arXiv:2611.00729, 2026-10-31).

A further relevant review is **Authorization Assurance for Tool-Using LLM Agents: A Structured Review of Enforcement Semantics and Effect-Level Security Evidence**, published in the *International Journal of Information Security* on 2026-11-10.

These are primary research references, not evidence that their authors know about Guardian or endorse it.

## 2. Comparison matrix

| Dimension | Guardian (public evidence snapshot) | FAVA | AgentCap |
|---|---|---|---|
| Main idea | Separate agent requests from authorization and protected execution | Permission-carrying agent execution using evidence-backed permission graphs | Runtime authorization external to the model, mediated at an MCP tool boundary |
| Policy representation | Guardian policy and action-bound permit mechanisms | Permission IR lowered into an evidence-backed permission graph | Declarative policy constraints over intent, trust, workflow prerequisites, authority, and argument provenance |
| Authorization decision | Guardian verification and permit validation | SMT-based policy verification | External runtime policy evaluation |
| Runtime enforcement | Protected-system/database enforcement is a central design target | Runtime gateway enforces solver result before effectful action | MCP wrapper mediates tool invocation and validates capability tokens |
| Cryptographic authority | Public evidence describes Ed25519-signed universal permits | Not the central contribution described in the paper abstract | Short-lived, budget-bounded capability tokens |
| Replay/delegation | Guardian includes local single-use redemption; PostgreSQL ticket redemption is branch-specific in the cited evidence snapshot | Permission graph and runtime enforcement; compare detailed paper for exact replay semantics | Session-bound parent-child delegation chains, attenuation, and controls against reuse across unrelated sessions |
| Protected-resource evidence | Synthetic PostgreSQL tests include direct-write denial, tenant isolation, ticket redemption, and synthetic transfer | Evaluations across OpenAgentSafety, OctoBench, and ActPlane; paper reports interception of violating traces in evaluated scenarios | Evaluations across AgentDojo and InjecAgent plus controlled adversarial scenarios |
| Key limitation to compare | Current public evidence does not establish production deployment, independent audit, or universal bypass resistance | Formal/model guarantees remain bounded by the modeled graph, gateway, and implementation assumptions | Token and wrapper guarantees remain bounded by the covered tools, token validation, and trusted runtime components |

**Important:** This table summarizes the published descriptions and the Guardian public evidence snapshot. It is not a source-code audit of FAVA or AgentCap, and it does not establish that any row is a unique feature.

## 3. Guardian evidence boundary used in this comparison

The public showcase's [Test Evidence](../evidence/TEST_EVIDENCE.md) records:

- Main-branch checkpoint: `639714f747029847cec2ec4aa5e72f33403abe04`, with a successful `Guardian Tests` run recording 817 tests.
- Separate PostgreSQL synthetic-lab branch: `b8a4f8ac003b5160cd7af405695d2b9e70aebaf6`, with a successful run recording 58 PostgreSQL-backed tests.
- The PostgreSQL remediation was **not merged into the audited main-branch checkpoint** described by that evidence report.
- The PostgreSQL lab uses synthetic accounts and a disposable test environment.
- The tested design has a distinct trust boundary: the redemption service verifies the Ed25519 permit; PostgreSQL validates a short-lived HMAC attestation and ticket bindings. PostgreSQL is not claimed to verify Ed25519 directly.
- The attestation key holder, database superuser, migration owner, and host administrator remain privileged trust dependencies.

The preceding details are a historical, revision-specific snapshot dated 2026-12-07. The current Guardian checkpoint is recorded immediately below; verify each cited commit and workflow before making external claims.

### Current Guardian checkpoint (2026-12-10)

The private implementation's current `main` is `6015f2868e17f9fad209da08024657337fad380b`, with PRs #183, #185, #186, #187 and the hardening PRs #191, #192 and #193 merged. Each tested head passed PostgreSQL 16 and 18 synthetic-lab CI before merge; the latest `main` commit has no post-merge CI result because the five push-triggered runs are recorded as failures, but job steps and logs are unavailable and the cause is unverified. See [current Test Evidence](../evidence/TEST_EVIDENCE.md).

## 4. What the authorization-assurance review adds

The November 2026 review analyzes a closed 30-source corpus and 92 source-claim records. It emphasizes that authorization claims must be matched to the actual enforcement point, observed protected effect, and residual assumptions.

Its reported gaps are corpus-bounded, not universal statements about the entire field. The review's search coverage cutoff was 2026-07-15. Therefore, it predates both FAVA (2026-07-29) and AgentCap (2026-10-31) and cannot be used to characterize those later papers' coverage of revocation or delegation.

The review proposes MAAP (Minimum Authorization-Assurance Profile) as a preliminary reporting framework, explicitly not a validated scoring or certification instrument.

This is directly useful to Guardian's evaluation methodology: report the exact claim, threat model, enforcement boundary, observation point, protected effect, and residual trust assumptions.

## 5. Preliminary conclusions

1. **The broad concept is not unique.** External authorization for AI agents, runtime mediation, capability tokens, and pre-execution policy enforcement are already active research areas.
2. **FAVA is a direct comparator** for formal policy verification and runtime interception.
3. **AgentCap is a direct comparator** for externalized runtime authorization, short-lived capabilities, and session-bounded delegation.
4. **Guardian's potentially differentiating research question is narrower:** how an independently verified, exact-action authorization can be carried into a protected database transaction and redeemed once under database-enforced role and tenant constraints.
5. **That potential distinction is not yet a novelty claim.** It must be compared with classical capability security, transaction authorization, database security, and other agent-execution systems.
6. The strongest contribution may be an openly documented, reproducible evaluation of the end-to-end enforcement boundary—not a claim to have invented AI-agent authorization.

## 6. Primary references

1. Yifan Zhang et al., [FAVA: Formal Authorization for Verified Agents with Evidence-Backed Permission Graphs](https://arxiv.org/abs/2607.27267), arXiv:2607.27267, 2026.
2. Aravinda Kashyap Kabbinamakki Suresh and Peng Gao, [AgentCap: Capability-Based Runtime Authorization for Secure LLM Agent Execution](https://arxiv.org/abs/2611.00729), arXiv:2611.00729, 2026.
3. Mohamed Abbas Elmasry, [Authorization Assurance for Tool-Using LLM Agents: A Structured Review of Enforcement Semantics and Effect-Level Security Evidence](https://doi.org/10.1007/s10207-026-01343-w), *International Journal of Information Security*, published 2026-11-10.

## 7. Required next literature checks

Before making any novelty statement:

- Read the full FAVA and AgentCap papers, including threat models, formal assumptions, appendices, and evaluation artifacts.
- Compare against capability-based security, object-capability systems, OAuth token exchange/delegation, database stored-procedure enforcement, transaction authorization, and trusted execution boundaries.
- Search for systems that bind signed authorization claims to database-side single-use redemption.
- Record negative findings as well as similar prior work.
- Ask an independent researcher to review the comparison.
