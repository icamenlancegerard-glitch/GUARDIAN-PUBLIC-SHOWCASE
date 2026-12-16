# Public PostgreSQL Lab — Independent Review Challenge

## Purpose

This challenge invites PostgreSQL engineers and security reviewers to reproduce,
inspect, and attempt to falsify the narrow claims made by the public CI lab.

The lab is a standalone synthetic demonstration. It does not import or test
Guardian's private implementation.

## Reproducible checkpoint

- Repository: `icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE`
- Main commit at this evidence checkpoint: `60c28aa487e86856c7e7b8b7a158d1c7dbd71db2`
- PostgreSQL image: `postgres:16.16-bookworm`
- Recorded server version: PostgreSQL 16.16
- Python: 3.12.16
- Test dependency: `psycopg[binary]==3.2.6`
- Main-branch CI run: [#49927367889](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/49927367889)
- Test result at this checkpoint: 10 passed

See [Public CI Lab](PUBLIC_CI_LAB.md) for local execution instructions.

## Properties under test

1. A conditional database UPDATE allows only one successful consumption of a
   synthetic permit.
2. Replays, wrong action/target/parameter digest, and expired permits are
   rejected.
3. Explicit rollback leaves the permit usable.
4. Killing a client process with SIGKILL before COMMIT leaves the uncommitted
   permit update rolled back after PostgreSQL detects the lost connection.
5. A permit that expires while its UPDATE is blocked on a row lock is rejected
   after the lock is released.
6. Twelve independent processes racing for one permit produce one winner.
7. A separate application login cannot directly SELECT or UPDATE the toy permit
   table, but can execute one narrowly granted SECURITY DEFINER function.
8. The toy table owner and function owner are separate non-login,
   non-superuser roles; neither has BYPASSRLS.

## Questions reviewers should try to falsify

- Can you produce two successful consumptions for the same permit under the
  tested isolation level?
- Can a waiting UPDATE consume a permit after its expiry time?
- Does the client-SIGKILL test actually leave the transaction uncommitted before
  killing the process?
- Can the application role read, insert, update, delete, truncate, alter, or
  otherwise mutate the backing table without the guarded function?
- Can the application role create objects in the function's schema, replace the
  function, or influence name resolution used by the SECURITY DEFINER function?
- Is the separation between table owner, function owner, and app login correctly
  enforced by PostgreSQL grants?
- Can you identify a test-design flaw, race, missing cleanup, or an assumption
  that does not hold on another supported PostgreSQL 16 minor release?

The current lab does not test all of these questions. Some are deliberately
listed as reviewer probes, not as already-verified properties.

## Boundaries and non-claims

This challenge does not establish:

- Guardian's private schema, roles, migrations, functions, or full lifecycle.
- Ed25519 verification, signing-key custody, issuer authentication, or policy
  correctness.
- RLS policy correctness (the toy role-boundary table does not enable RLS).
- Database-server crash recovery, storage failure, failover, or power loss.
- Resistance to a PostgreSQL superuser or database administrator.
- Real provider delivery, external idempotency, reconciliation, or exactly-once
  external effects.
- Production security, certification, or an independent audit of Guardian.

A passing run is evidence only for the exact public code, test cases, runtime,
and database version recorded above.

## How to report a finding

Open a [public repository issue](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/issues/new)
with:

- Exact commit SHA and PostgreSQL version.
- The smallest reproduction steps or test.
- Expected behavior versus observed behavior.
- Relevant sanitized output or logs.
- Whether the finding is a test flaw, a PostgreSQL behavior, or a security
  limitation in the demonstrated pattern.

Do not include credentials, private Guardian source, private logs, production
data, or sensitive third-party information. Constructive negative results are
welcome; the goal is to find where the claim stops holding.
