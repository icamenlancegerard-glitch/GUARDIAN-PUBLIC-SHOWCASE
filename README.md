# Guardian — An Authorization and Execution-Enforcement Architecture for AI Agents

**AI can request. Guardian verifies. The protected system enforces.**

Guardian is an engineering project developing an authorization and execution-enforcement architecture for AI agents and systems that can perform consequential actions.

Its central principle is straightforward:

> An AI model may propose an action. Its confidence must never become the authority to perform that action.

Guardian separates action proposals, evidence, identity, policy, authorization, and protected execution. The system that owns the protected resource must enforce the authorization boundary—not merely trust an upstream application response.

## Why Guardian exists

AI agents increasingly interact with business systems, databases, APIs, and external services. Those connections create a critical security question:

**How can an AI agent request an action without gaining the authority to approve or execute that action on its own?**

Guardian explores a separate authorization boundary that evaluates the identity, policy, evidence, and exact scope associated with a proposed action.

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

This is a high-level conceptual flow. It does not imply that every component is deployed as a separate process or that every integration is production-ready.

## Implemented & Tested Components

The private development repository contains working implementations and automated test coverage. The following summary distinguishes main-branch evidence from separate branch validation.

| Component | Evidence status | Verified scope |
|---|---|---|
| MCP authorization bridge | Main-branch CI passed | MCP request handling, server-defined action metadata, policy evaluation, and fail-closed `HOLD` behavior |
| Universal Action Permits | Main-branch CI passed | Ed25519 signatures, exact action/context binding, issuer scope, expiry, and revocation checks |
| Local single-use permit redemption | Main-branch CI passed | SQLite-backed single-use claims, replay rejection, concurrent redemption, and lost-acknowledgement handling |
| PostgreSQL synthetic execution boundary | Separate branch CI passed | Tenant RLS, database-enforced ticket redemption, direct-write denial, and synthetic transfer tests |
| Stripe adapter recovery | Main-branch offline tests passed | Fake-provider idempotency, ambiguous outcomes, persistent journal, and crash-recovery regression tests |

### Evidence and exact verification boundaries

See [TEST_EVIDENCE.md](evidence/TEST_EVIDENCE.md) for the test files, workflow names, commit revisions, CI run references, and limitations.

Key checkpoints:

- **Main branch:** `639714f747029847cec2ec4aa5e72f33403abe04` — `Guardian Tests` workflow passed with 817 tests.
- **PostgreSQL synthetic lab branch:** `b8a4f8ac003b5160cd7af405695d2b9e70aebaf6` — `Hosted Executor PostgreSQL Lab` passed with 58 PostgreSQL-backed tests. This remediation branch was not merged into the audited main-branch checkpoint.

The PostgreSQL lab is synthetic and branch-specific. It must not be confused with a production banking integration.

## Scope & Limitations

Guardian has working, tested implementation in its private development repository. The public showcase intentionally does not publish the private source code, migrations, raw internal logs, signing keys, credentials, or deployment secrets.

The current evidence supports evaluation of specific prototype components. It does **not** establish:

- Production readiness or certification.
- Protection of live money or real customer accounts.
- A completed independent third-party security audit.
- Universal prevention of unauthorized actions.
- PostgreSQL-side Ed25519 signature verification. In the tested synthetic design, permit verification occurs in a separate redemption service; PostgreSQL validates the attestation and enforces the ticket-redemption transaction.
- A real Stripe test-mode API integration. The reviewed Stripe adapter tests use offline fake-provider behavior; no live or test-mode Stripe API call is claimed.
- Immunity from a compromised redemption service, database superuser, migration owner, host administrator, or other privileged trust authority.
- Exactly-once execution across arbitrary external providers.

The project continues to distinguish implemented behavior, passing tests, branch-only work, and properties that remain unvalidated.

For the detailed evidence boundary, see [Test Evidence](evidence/TEST_EVIDENCE.md), [Architecture](docs/ARCHITECTURE.md), and [Threat Model](docs/THREAT_MODEL.md).

## Design Principles

- **No authority from confidence:** model output is a proposal, not permission.
- **Exact action binding:** permissions should bind the intended actor, action, target, executor, parameters, and validity period.
- **Fail closed:** missing, expired, revoked, mismatched, or uncertain authority should stop progression.
- **Replay resistance:** one-time claims and transaction boundaries must prevent repeated execution.
- **Independent enforcement:** the protected system must enforce the authorization boundary.
- **Evidence over claims:** every security statement should identify the exact test, revision, and environment supporting it.

## Research Workspace

The public research workspace records related work, a proposed research gap, and a reproducible evaluation protocol. These are preliminary materials, not claims of established novelty or independent validation.

- [Research index](research/README.md)
- [Prior-art matrix](research/PRIOR_ART_MATRIX.md)
- [Research gap and contribution hypothesis](research/RESEARCH_GAP.md)
- [Experimental protocol](research/EXPERIMENTAL_PROTOCOL.md)

## Intended Audience

Guardian is intended for technical discussion and evaluation with people working on:

- AI agent and MCP security
- Authorization and execution enforcement
- Identity and credential systems
- PostgreSQL security and transaction boundaries
- Human approval and policy governance
- Adversarial testing and security architecture

Any pilot, integration, or commercial evaluation would require a separately scoped technical review and deployment-specific verification.

## Public Showcase and Implementation Boundary

This repository is the public project showcase. It is separate from the private implementation repository.

Public documentation describes the architecture, threat model, and selected verification evidence without publishing private source code or secrets.

## Licensing

This repository includes an Apache License 2.0 file. The license applies to materials distributed in this public repository, subject to its terms. It does not publish or license the separate private implementation.

## Contact & Collaboration

For public technical questions, open a GitHub Issue or Discussion in this repository, where those features are enabled.

For confidential security or commercial inquiries, request the maintainer's dedicated inquiry channel through the [GitHub profile](https://github.com/icamenlancegerard-glitch). Do not post credentials, private implementation details, or sensitive vulnerability reports in public Issues.

No sale, acquisition, or licensing terms are implied by this showcase.
