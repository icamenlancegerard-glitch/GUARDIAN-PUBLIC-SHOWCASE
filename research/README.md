# Guardian Research Workspace

**Status: preliminary research workspace — not a peer-reviewed result or independent security assessment.**

This directory records the research questions, related work, proposed contribution, and reproducible evaluation plan for Guardian's authorization and execution-enforcement architecture.

## Research focus

**Independent authorization and protected-resource enforcement for consequential AI-agent actions.**

Working question:

> Can a protected resource enforce an exact, independently verified authorization decision so that an AI agent or ordinary executor cannot cause an in-scope protected effect through an unauthorized, replayed, expired, revoked, substituted, or concurrent request?

This is a research question, not a claim that Guardian has already solved every case.

## Documents

- [Prior-art matrix](PRIOR_ART_MATRIX.md) — comparison with FAVA, AgentCap, and authorization-assurance literature.
- [Research gap and contribution hypothesis](RESEARCH_GAP.md) — what Guardian may contribute and what remains unproven.
- [Experimental protocol](EXPERIMENTAL_PROTOCOL.md) — proposed synthetic, reproducible tests and reporting requirements.

## Evidence boundary

The public showcase's [Test Evidence](../evidence/TEST_EVIDENCE.md) records an evidence snapshot reviewed on 2026-12-08. It distinguishes:

- Main-branch CI evidence at the current recorded main commit (`180c5ede8c0d017ac72ef79b832200968ec4ddb4`).
- PostgreSQL synthetic-lab evidence from merged main work and the separate, still-unmerged PR #187 branch; see exact revisions in the evidence report.
- Offline fake-provider tests.
- Unvalidated and out-of-scope properties.

Those categories must not be collapsed. PR #187 remains open and draft. The real-PostgreSQL session-kill fault-injection commit `9528b7a` is local-only and has not run in CI. Before any grant application or external research claim, re-check the private repository and every cited workflow run.

## Publication rules

1. Do not publish private source code, migrations, credentials, signing keys, secrets, raw internal logs, or sensitive reproduction instructions.
2. Do not call branch-only work merged or main-branch verified.
3. Do not describe a test result as a production guarantee or independent audit.
4. Cite primary research sources and state the version/date reviewed.
5. Label hypotheses, planned experiments, completed tests, and externally reviewed results separately.
6. Update this workspace through a reviewable branch and pull request. Do not merge without explicit maintainer approval.

## Current status

| Item | Status |
|---|---|
| Prior-art identification | Preliminary |
| Research-gap hypothesis | Proposed; novelty not established |
| Experimental protocol | Proposed; not yet executed as a complete study |
| Independent review | Not yet obtained |
| Funding proposal | Not yet prepared |
