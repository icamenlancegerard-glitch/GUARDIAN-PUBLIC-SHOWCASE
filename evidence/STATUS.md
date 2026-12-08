# Evidence and Validation Status

**Status: research prototype. Evidence snapshot reviewed 2026-12-08.**

A passing test establishes only the behavior exercised by that test, against the exact revision and environment recorded below. CI success is not production security certification or an independent audit.

## Current implementation checkpoint

The private implementation repository `icamenlancegerard-glitch/the-guardian` has current `main` at:

`180c5ede8c0d017ac72ef79b832200968ec4ddb4`

Merged work includes PR #183 (A+B), PR #185 (C), and PR #186 (D).

PR [#187 — E](https://github.com/icamenlancegerard-glitch/the-guardian/pull/187) is still **open, draft, and unmerged**. Its pushed branch head is `3ad52589dbf0a86cd9320f53fec5c1751490fd68`.

## Publicly stated project status

| Area | Public status |
|---|---|
| MCP authorization request path | Implemented and covered by tests; current path deliberately returns HOLD and does not issue permits or execute actions |
| Universal Action Permits | Implemented and covered by main-branch tests; prototype key/issuer registries are not production KMS |
| Local single-use redemption | SQLite primitive implemented and covered by tests; distinct from hosted PostgreSQL executor |
| PostgreSQL synthetic enforcement | Tested in disposable PostgreSQL labs; exact branch/revision boundaries are documented in Test Evidence |
| Bootstrap authority separation | D merged to main; E remains branch-only in PR #187 |
| Real PostgreSQL session-kill fault injection for E cleanup | Local commit `9528b7a` reported but not pushed or run; no CI evidence |
| Stripe adapter | Offline FakeStripeGateway tests only; real Stripe test-mode integration not established |
| Human approval identity | Not established as independently verified identity |
| Production key custody / KMS | Not established |
| Hosted production deployment | Not established |
| Independent security audit | Not performed |
| Customer / live-system validation | Not performed |
| Production readiness | Not established; not claimed |

## Verified CI checkpoints

### Main branch — D merge

- Commit: `180c5ede8c0d017ac72ef79b832200968ec4ddb4`
- Reported checks: 11/11 successful.
- Environment-contract suite: 33 tests.
- PostgreSQL Lab and non-superuser lab: 83 tests each on PostgreSQL 16 and PostgreSQL 18.

### PR #187 — E branch only

- Branch: `split/e-s2-s3-separated-authority-bootstrap`
- Commit: `3ad52589dbf0a86cd9320f53fec5c1751490fd68`
- Reported CI checks: 15/15 successful.
- Guardian Tests: 854 passed.
- PostgreSQL S3 lab: 83 tests each on PostgreSQL 16 and PostgreSQL 18.
- This branch is not merged into main.

The local commit `9528b7a` is not part of either checkpoint and must not be represented as tested.

## Evidence publication policy

Every published result should include:

- exact repository and commit revision
- test name and scope
- database/runtime/provider version where relevant
- whether the result is local, CI, staging, or production
- pass/fail totals and skipped tests
- known limitations and unresolved findings

Do not publish private source code, migrations, credentials, signing keys, secrets, raw internal logs, or sensitive reproduction steps.

## What is not being claimed

- No claim that all attack paths have been tested.
- No claim that passing tests prove the absence of vulnerabilities.
- No claim that private CI results are independently reproducible by public readers.
- No claim that the prototype protects live money, production credentials, or real external accounts.
- No claim of production deployment, independent audit, certification, or customer validation.
- No claim that PR #187 or local commit `9528b7a` is merged into main.

## Review and collaboration

Technical reviewers may request a scoped discussion of architecture and validation evidence through the maintainer's GitHub profile. Access to private implementation or internal evidence is not automatic and requires a separately agreed review process.
