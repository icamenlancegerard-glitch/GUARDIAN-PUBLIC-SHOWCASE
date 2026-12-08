# Guardian Research Gap and Contribution Hypothesis

**Status:** Proposed research direction. Novelty and effectiveness are not established.

## 1. Problem statement

AI agents can request operations that alter protected resources. A model's reasoning, a tool wrapper's approval, or an upstream policy decision is not sufficient if another execution path can still change the protected resource without enforcing the same authorization.

The research problem is therefore not simply whether an agent can be told to obey a policy. It is whether the protected resource can enforce the exact authorization decision for the action that changes its state.

## 2. Working research question

> Can an independently verified, exact-action authorization be bound to a single-use execution ticket and enforced atomically at a protected database boundary, such that unauthorized, replayed, expired, revoked, substituted, cross-tenant, or concurrent requests do not produce an unauthorized protected-state change within a clearly defined threat model?

This question is deliberately narrower than general AI alignment or the full field of AI safety.

## 3. Contribution hypothesis

Guardian's potential contribution is an implementation and empirical evaluation of a composed authorization path:

1. An AI agent or workflow proposes an action but does not receive authority from that proposal.
2. A verifier checks the issuer, executor, tenant, action, immutable target, exact parameters, policy context, validity, revocation, and required approval.
3. The verifier issues a short-lived, unpredictable, single-use execution ticket bound to the verified authorization.
4. The executor does not possess a general direct-write path to the protected resource.
5. The protected database enforces ticket redemption and the corresponding synthetic state transition atomically.
6. Reuse, substitution, expiry, revocation, tenant mismatch, or invalid attestation causes a fail-closed result.
7. The system records enough evidence to reconcile the request, authorization, redemption, and resulting state.

The public evidence snapshot describes a prototype of several of these mechanisms, including a separate PostgreSQL synthetic lab. The PostgreSQL work is branch-specific in the evidence report and must not be represented as merged into the audited main checkpoint.

## 4. What this research is not claiming

This project does not claim to:

- Solve AI alignment, deception, hallucination, or all agent safety problems.
- Invent external authorization, capability tokens, runtime gateways, or least privilege.
- Prove universal non-bypassability.
- Protect live banking systems or real customer funds.
- Eliminate trust in database superusers, migration owners, operating-system administrators, or cryptographic key custodians.
- Establish production readiness or independent security certification.
- Guarantee exactly-once effects across arbitrary third-party services.

## 5. Research hypotheses to test

- **H1 — Exact binding:** A ticket bound to actor, tenant, action, target, executor, and exact parameters rejects any altered field.
- **H2 — Single-use redemption:** Concurrent or repeated attempts using the same ticket produce at most one authorized synthetic state transition.
- **H3 — Protected-resource enforcement:** The ordinary executor role cannot mutate protected state through direct SQL paths outside the approved redemption function.
- **H4 — Tenant isolation:** A valid authorization for one tenant cannot be used to affect another tenant's protected state.
- **H5 — Revocation and expiry:** A request presented after the applicable revocation or expiry boundary is rejected according to the explicitly defined consistency and timing model.
- **H6 — Fail-closed behavior:** Missing, malformed, unavailable, or mismatched authorization evidence does not produce a protected state change.
- **H7 — Honest residual-boundary reporting:** Compromise of explicitly trusted components (for example, the redemption service holding an attestation key or a database superuser) is either contained by additional controls or recorded as an out-of-scope residual risk.

## 6. Threat model boundary

### In-scope adversarial behavior

- Malicious or compromised AI requester.
- Caller-supplied authority or identity substitution.
- Parameter, target, action, executor, or tenant substitution.
- Reuse of a previously redeemed ticket.
- Expired or revoked authorization.
- Concurrent redemption races.
- Attempted direct writes using the ordinary executor role.
- Missing, unavailable, malformed, or inconsistent authorization state.

### Trusted dependencies and residual risks

The current synthetic design has important trusted components and assumptions. The research must explicitly test or document:

- Redemption service integrity and custody of its HMAC attestation key.
- Trust-store and issuer-key integrity.
- Database superuser, migration owner, and privileged administrative paths.
- Host and runtime integrity.
- Time source and expiry semantics.
- Human approval identity and authority.
- Correctness of database functions, grants, and migrations.

A compromised component that is explicitly trusted must not be silently treated as an in-scope bypass the system has already solved. It should be tested as a separate threat scenario or recorded as a residual assumption.

## 7. How this differs from adjacent work

FAVA studies evidence-backed permission graphs, formal policy verification, and runtime interception. AgentCap studies external runtime authorization, capability tokens, and session-bounded delegation.

Guardian should not claim differentiation merely because it also has a verifier, a gateway, signed permissions, or a one-time token. The narrower hypothesis is the composition and measurement of:

- independent permit verification;
- separation of verifier and ordinary executor privileges;
- exact-action ticket binding;
- database-enforced single-use redemption;
- tenant and role isolation;
- observed protected-state effects under adversarial and concurrent tests.

A literature review must still determine whether this composition has already been implemented or evaluated elsewhere.

## 8. Success criteria

A credible result requires more than passing tests:

- A versioned threat model and explicit trust assumptions.
- A frozen code revision and reproducible disposable environment.
- Positive controls showing a valid request can complete.
- Negative controls showing invalid requests are rejected.
- Protected-state inspection, not only HTTP responses or tool-call logs.
- Repeated and concurrent runs.
- Complete reporting of failures, flaky behavior, skipped cases, and limitations.
- Independent technical review where feasible.

The strongest defensible conclusion will be bounded to the exact revision, environment, threat model, and tested attack paths.
