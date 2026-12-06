# Guardian — Public Threat Model Summary

## Security objective

Reduce the chance that unverified information, model output, stale authority, or a substituted request becomes permission for a consequential action.

Guardian is a research prototype. This document summarizes threat categories and intended controls; it is not a certification, complete security specification, or claim that every threat is already mitigated.

## Assets to protect

- Integrity of authorization decisions
- Identity and authority bindings
- Protected records and external actions
- Signing and verification trust
- Approval state
- Replay and idempotency state
- Audit and reconciliation records
- Confidential implementation details and credentials

## Adversaries and failure sources

The design considers malicious or compromised agents, malicious or mistaken users, compromised integrations, stale or forged evidence, concurrent requests, configuration drift, provider failures, and accidental operator error.

It also considers failures that occur without a malicious actor, such as network timeouts, retries, process crashes, stale caches, and partial completion.

## Threat categories

| Threat | Example | Intended defensive direction |
|---|---|---|
| Evidence forgery | A request relies on fabricated source material | Provenance and integrity checks |
| Stale evidence | Old information is treated as current | Freshness and expiry checks |
| Conflicting evidence | Contradictory claims are hidden or ignored | Conflict detection and review |
| Identity substitution | One actor is represented as another | Trusted identity and credential validation |
| Permission escalation | A low-risk request is used to justify a higher-risk action | Explicit risk and policy evaluation |
| Permit tampering | Action details change after authorization | Bind permission to exact action context |
| Replay | A previously used permission is presented again | One-time claims, expiry, and replay state |
| TOCTOU race | Relevant state changes between check and use | Final revalidation and atomic enforcement |
| Approval abuse | Requester approves their own action or approval is misattributed | Independent approval identity and policy |
| Enforcement bypass | A runtime can modify protected state through another path | Enforce permissions at the protected resource |
| External-effect ambiguity | A timeout is mistaken for proof that an action did not happen | Idempotency and reconciliation |
| Configuration drift | A security-relevant role, policy, or setting changes unexpectedly | Explicit configuration checks and drift detection |

## Fail-closed expectations

The intended behavior is to stop or hold progression when required evidence or authority is missing, expired, revoked, mismatched, ambiguous, or unavailable.

A fail-closed application response is not sufficient if another process, credential, database role, administrative path, or provider interface can still perform the protected action. All relevant paths must be included in deployment-specific verification.

## Trust dependencies

Guardian cannot manufacture trust in external systems. A real deployment must identify and protect:

- identity providers and issuer-key registries
- human approval identity and authorization
- signing-key custody and rotation
- database administrators and privileged bootstrap paths
- runtime and operating-system enforcement
- external provider APIs and idempotency semantics
- audit storage and time sources

These dependencies must be explicit in the threat model. A signed report proves what a key signed; it does not prove that the observer, host, provider, or underlying real-world claim is trustworthy.

## Out of scope for this public prototype

This showcase does not claim:

- production-grade protection of live financial accounts
- universal prevention of all unauthorized actions
- kernel, hypervisor, or hardware-backed isolation
- independent identity proof for real people
- atomic transactions across arbitrary third-party providers
- immunity from privileged administrators or compromised trust roots
- completion of an independent third-party security audit

## Verification standard

Security claims should be tied to reproducible tests and a clearly stated boundary:

1. Name the exact property under test.
2. Identify the component, identity, and environment exercised.
3. Include positive and negative controls.
4. Test alternate direct and indirect paths.
5. Record failures, limitations, and untested environments.
6. Do not generalize a local or branch-specific test into a production guarantee.

See [Evidence & Status](../evidence/STATUS.md) for the current public validation summary.
