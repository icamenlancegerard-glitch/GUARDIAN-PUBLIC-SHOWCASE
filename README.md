# THE GUARDIAN

**AI can request. Guardian verifies. The protected system must enforce.**

The Guardian is a research prototype exploring an evidence-governed authorization boundary between AI-assisted decisions and consequential actions.

Its central question is simple:

> How can an AI system help decide what should happen without becoming the authority that decides whether it is allowed to happen?

Guardian is designed around explicit evidence, identity, policy, authorization, and execution boundaries. A model may propose an action or provide analysis. That output must not, by itself, grant permission or cause a consequential action.

**Project status: research prototype. Not production-ready. Not an independently audited security product.**

---

## Why this exists

AI agents are increasingly connected to tools that can change business records, send messages, initiate workflows, and interact with external services. A model's confidence is not proof of identity, permission, correctness, or safe execution.

Guardian explores a separate control layer that can evaluate whether a proposed action has the required evidence and authority before an execution system considers it.

The design principle is:

**AI can request. Guardian verifies. The protected system enforces.**

The final clause matters: a policy decision or signed permit is not enough if the system that owns the protected data can ignore it. Enforcement must exist at the actual authority boundary.

## High-level flow

```text
AI / HUMAN / WORKFLOW
        |
        | proposed action + context
        v
EVIDENCE & PROVENANCE
        |
        v
POLICY / RISK / IDENTITY CHECKS
        |
        v
AUTHORIZATION DECISION
        |
        +---- HOLD / REJECT / HUMAN REVIEW
        |
        v
SHORT-LIVED, ACTION-BOUND PERMISSION
        |
        v
PROTECTED EXECUTION BOUNDARY
        |
        v
AUDIT / RESULT / RECONCILIATION
```

This is a conceptual overview, not a claim that every stage is deployed or independently enforced in a production environment. See [Architecture](docs/ARCHITECTURE.md) and [Threat Model](docs/THREAT_MODEL.md).

## Design principles

- **No authority from confidence:** model output is input to review, not authorization.
- **Evidence before authority:** provenance, integrity, freshness, and conflicts matter.
- **Exact action binding:** an authorization should be tied to the intended action, target, executor, and parameters.
- **Fail closed:** missing, stale, mismatched, revoked, or uncertain authority should stop progression or require review.
- **Replay and race awareness:** retries, duplicate requests, state changes, and time-of-check/time-of-use gaps must be treated as security concerns.
- **Enforcement at the protected system:** the database or external system that owns the resource must enforce the boundary; an application-level decision alone is insufficient.
- **Honest assurance:** tests demonstrate only the properties and environments they actually exercise.

## What exists today

Guardian is an evolving research and engineering prototype. The private development repository contains the implementation and detailed validation work. This public repository intentionally contains a high-level description and a limited status summary, not the core source code.

Current scope and limitations are recorded in [Evidence & Status](evidence/STATUS.md). In particular:

- The project is not a production payment or financial execution service.
- It does not claim universal prevention of unauthorized actions.
- A passing test suite does not establish process isolation, production database enforcement, provider-side atomicity, or real-world truth.
- Human identity, approval authority, key custody, deployment controls, and external provider guarantees remain deployment-specific trust dependencies.
- No independent third-party security audit is claimed.

## Intended use and audience

The project is intended for technical discussion with people working on:

- AI agent authorization and tool-use safety
- security architecture and policy enforcement
- identity, credentials, and approval workflows
- protected execution systems and auditability
- adversarial testing of authorization boundaries

It is not currently offered as a production-ready security control. Any pilot or integration would require a scoped threat model, deployment-specific engineering, and independent verification appropriate to the risk.

## Repository boundary

This is the **public showcase**, not the implementation repository.

It does not contain the private Guardian source code, production credentials, signing keys, database migrations, or deployment secrets. Public documentation can still reveal design information, so the project will publish only material reviewed for security and accuracy.

## Licensing

This repository includes an Apache License 2.0 file. That license applies to material distributed in this public repository, subject to its terms. It does not make the separate private implementation available or grant access to repositories that are not published here.

## Contact and collaboration

For technical discussion, research collaboration, or carefully scoped commercial conversations, use the maintainer's [GitHub profile](https://github.com/icamenlancegerard-glitch).

A private technical review or demonstration may be considered after scope, confidentiality, and access requirements are agreed. No sale, acquisition, or licensing terms are implied by this showcase.

---

**The Guardian is being built around a constraint, not a promise: no AI system should gain authority merely because it can ask to act.**
