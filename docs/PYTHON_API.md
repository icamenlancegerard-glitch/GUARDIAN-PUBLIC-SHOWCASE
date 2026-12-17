# Python API — guardian-pg-gate

guardian-pg-gate 0.1.0 is a narrow PostgreSQL reference implementation for issuing, consuming, and revoking action-bound, single-use permits.

It is a database enforcement primitive, not a complete authorization service or the private Guardian implementation.

## Install

After this branch is merged, install directly from the public repository:

```bash
python -m pip install "git+https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE.git"
```

Requirements: Python 3.12 or newer and PostgreSQL 16 or newer. The package currently pins psycopg 3.2.6.

## Install the database schema

Use a PostgreSQL superuser against the intended database. The installer creates the guardian_gate schema and four cluster-wide NOLOGIN group roles:

- guardian_gate_table_owner — owns the permit table.
- guardian_gate_function_owner — owns the SECURITY DEFINER consume function and has only the required table-column privileges.
- guardian_gate_issuer — may insert permits and revoke unconsumed permits.
- guardian_gate_executor — may execute the guarded consume function but has no direct permit-table privileges.

Run:

```bash
export PG_DSN='postgresql://postgres:ADMIN_SECRET@localhost:5432/your_database'
guardian-pg-gate install
```

The roles are PostgreSQL cluster roles, not database-local objects. The schema and table are database-local. Do not reuse these role names for unrelated applications. Provision separate LOGIN roles for the issuer and executor and grant only the corresponding group role:

```sql
CREATE ROLE your_issuer_login LOGIN;
GRANT guardian_gate_issuer TO your_issuer_login;

CREATE ROLE your_executor_login LOGIN;
GRANT guardian_gate_executor TO your_executor_login;
```

Set login passwords through your normal secret-management process. The issuer and executor must not share credentials. Never give the executor membership in guardian_gate_issuer.

The installer is intended for a dedicated test or evaluation database. Managed PostgreSQL platforms with restricted role-management capabilities have not been validated.

## API

### parameters_sha256(parameters)

Returns the SHA-256 digest of a deterministic JSON serialization of a Python mapping.

Serialization uses sorted keys, compact separators, UTF-8, and rejects NaN/Infinity and non-JSON values. This is deterministic for supported Python JSON values; it is not RFC 8785 canonical JSON and is not automatically compatible with every other language's serializer.

### issue_permit(conn, *, action, target, parameters, expires_at, permit_id=None)

Insert a permit through a connection authorized for guardian_gate_issuer.

- action and target must be non-empty strings without surrounding whitespace.
- parameters must be JSON-compatible.
- expires_at must be a future timezone-aware datetime.
- permit_id is optional; a UUID is generated when omitted.
- Returns the permit UUID.
- Does not commit. The caller controls the transaction.

The database credential is the issuer trust boundary in this reference implementation. The package does not verify an Ed25519 signature, authenticate an external issuer, or evaluate a policy.

### consume_permit(conn, *, permit_id, action, target, parameters)

Consume a permit through the low-level SECURITY DEFINER database function using a connection authorized for `guardian_gate_function_owner`.

**This is an internal enforcement primitive for a trusted protected-resource function—not a direct executor API.** The executor role is intentionally denied EXECUTE on this low-level function. Instead, the executor should call a narrowly scoped, resource-specific SECURITY DEFINER function (such as `guardian_gate.apply_demo_credit` in [the demo setup](../examples/setup_demo.sql)). That protected function validates the request, calls `consume_permit` under its own function-owner identity, and performs the protected database write in the same transaction.

This separation prevents an executor from consuming a permit independently of the protected effect. Do not grant `guardian_gate_function_owner` membership to the executor.

Returns:

- True — this transaction changed the matching, unexpired, unconsumed, unrevoked permit.
- False — the permit is unknown, expired, revoked, already consumed, or does not match the supplied action, target, or parameter digest.

The function performs a conditional UPDATE using the PostgreSQL clock and row locking. The executor role cannot directly execute this low-level function or read/modify the permit table.

Does not commit. The caller controls the transaction.

### revoke_permit(conn, *, permit_id)

Revoke an unconsumed permit using a connection authorized for guardian_gate_issuer.

- Returns True when an unused permit is revoked.
- Returns False when the permit is unknown, already consumed, or already revoked.
- The executor role cannot revoke permits.
- Does not commit. The caller controls the transaction.

## Transaction boundary

When the protected effect is also a PostgreSQL operation in the same database, the executor must call a protected-resource function that consumes the permit and performs the write inside one transaction. See [the complete demo function](../examples/setup_demo.sql) and [executor process](../examples/execute_demo_action.py).

The low-level `consume_permit()` function is called by the protected-resource function under `guardian_gate_function_owner`; it is not called directly by the executor. The executor receives EXECUTE only on the resource-specific function. This prevents the executor from consuming authorization without invoking the protected operation.

If the protected database write fails before commit, both the write and permit consumption roll back. If the transaction commits, both changes commit. This guarantee applies only to operations in the same PostgreSQL transaction.

This does not make a remote API call, payment-provider request, message publication, or other external side effect atomic with PostgreSQL. Do not describe this primitive as exactly-once external execution. External effects require provider-specific idempotency, durable intent/outbox patterns, and reconciliation.

## Error handling

- Malformed local input raises PermitInputError.
- PostgreSQL permission, connectivity, constraint, and transaction errors are raised by psycopg.
- A normal authorization mismatch returns False; callers must fail closed and must not perform the protected effect.

Do not convert database errors or False results into success.

## Security boundaries

This release does not include:

- Cryptographic permit signatures, issuer identity verification, or key management.
- A policy engine, human approval workflow, API server, or action dispatcher.
- A built-in audit/event history or permit-status query API.
- RLS policies or protection against database superusers/DBAs.
- External provider delivery, provider idempotency, or reconciliation.
- Production migration/operations hardening, backups, failover, monitoring, or independent security review.

The public integration tests exercise the package against synthetic PostgreSQL 16.16. Passing tests establish only the listed assertions for the tested revision and environment.
