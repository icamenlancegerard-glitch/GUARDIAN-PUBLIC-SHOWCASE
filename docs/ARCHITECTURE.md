# Guardian — High-Level Architecture

## Purpose

Guardian explores an authorization and evidence-governance layer between an AI-assisted requester and a system capable of performing consequential actions.

The architecture is intentionally described at a high level in this public repository. Detailed implementation, schemas, migrations, and internal test cases remain in the private development repository.

## Conceptual components

### 1. Requesting system

An AI agent, human operator, or workflow proposes an action. The request is treated as untrusted input.

The requester should not be able to grant itself permission merely by asserting that an action is safe or necessary.

### 2. Evidence and provenance

The system evaluates the evidence associated with a decision. Relevant questions include:

- Where did the evidence originate?
- Is its integrity verifiable?
- Is it fresh enough for this decision?
- Are there duplicate, dependent, or conflicting sources?
- Does the evidence actually support the requested action?

A valid signature can establish that a trusted key signed a particular statement. It does not, by itself, prove that the statement is true.

### 3. Policy and risk evaluation

A deterministic policy layer evaluates the requested action against configured rules and risk requirements.

Unknown or insufficiently specified actions should not become permitted by default. Higher-consequence or irreversible actions may require human review or additional authority.

### 4. Identity and authorization

The authorization boundary evaluates the relevant actor, role, policy version, and approval requirements.

A permission should be narrow and bound to the intended action. Conceptually, this includes the action, target, executor, exact parameters or their digest, expiry, and replay-resistant identity.

### 5. Protected execution boundary

The system that owns the protected resource must enforce authorization independently.

This is a critical architectural requirement, not a guarantee established merely because an upstream component returned an approval decision. Database permissions, transaction boundaries, provider behavior, and runtime isolation must be verified in the actual deployment.

### 6. Audit and reconciliation

The system should preserve enough structured evidence to explain what was requested, what was checked, what decision was made, and what happened afterward.

An uncertain external result must not automatically be treated as proof that an action failed. Retrying consequential actions requires reliable idempotency and reconciliation appropriate to the external provider.

## Conceptual sequence

```text
Requester
   |
   | action proposal
   v
Evidence / Provenance
   |
   v
Policy + Risk + Identity
   |
   v
Authorization decision
   |                 |
   | HOLD / REVIEW   | eligible
   v                 v
Stop / Human      Action-bound permission
                     |
                     v
              Protected system
                     |
                     v
               Audit / Result
                     |
                     v
             Reconciliation
```

## Trust boundaries

| Boundary | Security question |
|---|---|
| Requester → Guardian | Can untrusted input impersonate an authorized actor? |
| Evidence → decision | Can forged, stale, duplicated, or conflicting evidence influence authority? |
| Policy → permission | Can policy drift or an unknown action become permissive? |
| Permission → executor | Can the action, target, executor, or parameters be substituted? |
| Executor → protected resource | Can the executor bypass the authorization check through another path? |
| External provider → audit | Can a timeout or lost response cause an unsafe duplicate retry? |

## Important limitations

This diagram describes intended separation of responsibilities. It is not a deployment diagram and does not imply that all components currently run in separate processes or independent security domains.

The current project remains a research prototype. Production use would require deployment-specific enforcement, trustworthy identity and key management, protected state, provider-specific idempotency, operational monitoring, and independent security review.
