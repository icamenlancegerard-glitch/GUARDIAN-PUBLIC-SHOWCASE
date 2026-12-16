# Evidence and Validation Status

**Status: research prototype. Private implementation evidence snapshot reviewed 2026-12-10; public showcase lab checkpoint updated 2026-12-16.**

A passing test establishes only the behavior exercised by that test, against the exact revision and environment recorded below. CI success is not production security certification or an independent audit.

## Current implementation checkpoint

The private implementation repository `icamenlancegerard-glitch/the-guardian` has current `main` at:

`6015f2868e17f9fad209da08024657337fad380b`

Merged work includes PR #183 (A+B), #185 (C), #186 (D), #187 (E, separated-authority bootstrap) and the hardening PRs #191, #192 and #193. See [Test Evidence](TEST_EVIDENCE.md) for the exact tested revisions.

**The latest `main` commit has no post-merge CI result** because the five push-triggered runs are recorded as failed, but job steps and logs are unavailable to establish why. Do not label this a billing failure or a code failure without further evidence; each merged head was tested before merge.

## Public showcase PostgreSQL CI lab (separate from private implementation)

The public showcase now contains a standalone synthetic PostgreSQL lab. It is
not the private Guardian implementation and must not be represented as testing
that implementation.

- **Public repository:** `icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE`
- **Public main commit:** `60c28aa487e86856c7e7b8b7a158d1c7dbd71db2`
- **PostgreSQL:** 16.16 (`postgres:16.16-bookworm`)
- **Python:** 3.12.16
- **CI run:** [#49927367889](https://github.com/icamenlancegerard-glitch/GUARDIAN-PUBLIC-SHOWCASE/actions/runs/49927367889)
- **Result:** 10 tests passed

The public tests cover conditional one-use consumption, replay and exact binding,
expiry, explicit rollback, client-process SIGKILL before commit, expiry during
row-lock contention, a 12-process race, and a toy PostgreSQL role/function
boundary. The toy role test does not enable RLS.

See [Public CI Lab](../docs/PUBLIC_CI_LAB.md) for test details and
[Independent Review Challenge](../docs/REVIEW_CHALLENGE.md) for reproducibility
and reviewer questions.

This result does not change the private implementation's evidence status
above. It does not establish Guardian production security, cryptographic
verification, provider delivery, exactly-once external effects, or an
independent security audit.

## Publicly stated project status

| Area | Public status |
|---|---|
| MCP authorization request path | Implemented and covered by tests; current path deliberately returns HOLD and does not issue permits or execute actions |
| Universal Action Permits | Implemented and covered by main-branch tests; prototype key/issuer registries are not production KMS |
| Local single-use redemption | SQLite primitive implemented and covered by tests; distinct from hosted PostgreSQL executor |
| PostgreSQL synthetic enforcement | Tested in disposable PostgreSQL labs; exact branch/revision boundaries are documented in Test Evidence |
| Bootstrap authority separation | Merged to main; tested in PostgreSQL 16 and 18 synthetic labs at the heads recorded in Test Evidence |
| Real PostgreSQL session-kill fault injection for bootstrap cleanup | Run in CI on PostgreSQL 16 and 18 for chosen injection points; not exhaustive |
| Stripe adapter | Offline FakeStripeGateway tests only; real Stripe test-mode integration not established |
| Human approval identity | Not established as independently verified identity |
| Human security review | Not performed; all reviews so far were AI-assisted |
| Open hardening items | Tracked privately; installation-credential handling after install is an open design decision |
| Production key custody / KMS | Not established |
| Hosted production deployment | Not established |
| Independent security audit | Not performed |
| Customer / live-system validation | Not performed |
| Production readiness | Not established; not claimed |

## Verified CI checkpoints

See [Test Evidence](TEST_EVIDENCE.md), section 2, for the exact tested revisions and results. This file does not duplicate them, to avoid the two drifting apart.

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
- No claim that the latest `main` commit has a post-merge CI result (see above).
- No claim of human security review.

## Review and collaboration

Technical reviewers may request a scoped discussion of architecture and validation evidence through the maintainer's GitHub profile. Access to private implementation or internal evidence is not automatic and requires a separately agreed review process.
