#!/usr/bin/env python3
"""Run the public PostgreSQL lab and emit machine-readable + Markdown evidence.

The report describes only this repository's synthetic test harness. It is not
an assessment of Guardian's private implementation or a production system.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

import psycopg


CATALOG = {
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_first_consumption_succeeds_and_replay_is_rejected": {
        "id": "PERMIT-01", "scenario": "First use and replay",
        "threat": "A caller retries an already consumed permit.",
        "expected": "First consumption succeeds; the replay is rejected.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_exact_action_target_and_parameter_binding_is_required": {
        "id": "PERMIT-02", "scenario": "Exact action binding",
        "threat": "A permit is presented for a different action, target, or parameter digest.",
        "expected": "Mismatched bindings are rejected; the exact binding can consume the permit.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_expired_permit_is_rejected": {
        "id": "PERMIT-03", "scenario": "Expired permit",
        "threat": "A caller attempts to consume a permit after its expiry.",
        "expected": "The expired permit is rejected.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_rollback_does_not_consume_the_permit": {
        "id": "PERMIT-04", "scenario": "Transaction rollback",
        "threat": "A transaction updates the permit but rolls back before commit.",
        "expected": "The rolled-back consumption is not durable; a later attempt succeeds.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_sigkill_of_client_before_commit_rolls_back_consumption": {
        "id": "PERMIT-05", "scenario": "Client process killed before commit",
        "threat": "The client process dies while its permit update is uncommitted.",
        "expected": "After PostgreSQL detects the lost connection and rolls back, the permit remains usable.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_permit_that_expires_while_waiting_for_row_lock_is_rejected": {
        "id": "PERMIT-06", "scenario": "Expiry during row-lock wait",
        "threat": "A permit is valid when the UPDATE starts but expires while blocked on a row lock.",
        "expected": "The permit is rejected after the lock is released and the predicate is re-evaluated.",
    },
    "test_atomic_permit.PublicPostgresPermitPrimitiveTests.test_twelve_processes_racing_for_one_permit_yield_one_winner": {
        "id": "PERMIT-07", "scenario": "Twelve-process race",
        "threat": "Independent processes concurrently attempt to consume the same permit.",
        "expected": "Exactly one process consumes the permit successfully.",
    },
    "test_role_boundary.PublicPostgresRoleBoundaryTests.test_roles_are_separate_and_non_privileged": {
        "id": "ROLE-01", "scenario": "Role separation",
        "threat": "Application, function-owner, and table-owner privileges are improperly combined.",
        "expected": "The lab roles have the configured non-privileged attributes and distinct ownership.",
    },
    "test_role_boundary.PublicPostgresRoleBoundaryTests.test_application_role_cannot_read_or_update_table_directly": {
        "id": "ROLE-02", "scenario": "Direct table access denied",
        "threat": "The restricted application login attempts direct SELECT or UPDATE on protected test data.",
        "expected": "Direct table access is denied by PostgreSQL privileges.",
    },
    "test_role_boundary.PublicPostgresRoleBoundaryTests.test_application_role_can_execute_guarded_function_once": {
        "id": "ROLE-03", "scenario": "Guarded function execution",
        "threat": "The application role needs a narrow path to consume a permit without direct table access.",
        "expected": "The guarded function allows one use and rejects the replay.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_app_cannot_create_objects_in_protected_schema": {
        "id": "SD-01", "scenario": "Protected schema CREATE denied",
        "threat": "The application role attempts to create an object in the protected schema.",
        "expected": "PostgreSQL denies object creation.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_app_cannot_replace_drop_or_reassign_protected_function": {
        "id": "SD-02", "scenario": "Protected function tampering denied",
        "threat": "The application role attempts to replace, drop, or reassign the protected function.",
        "expected": "All tested function-tampering operations are denied.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_temp_object_shadowing_does_not_change_protected_table_target": {
        "id": "SD-03", "scenario": "Temporary-object shadowing",
        "threat": "The application role creates a temporary table with the protected table's unqualified name.",
        "expected": "The SECURITY DEFINER function updates the schema-qualified protected table, not the temporary table.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_function_is_security_definer_with_fixed_search_path_and_narrow_grants": {
        "id": "SD-04", "scenario": "SECURITY DEFINER configuration",
        "threat": "The privileged function has unsafe execution context or overly broad grants.",
        "expected": "The function is SECURITY DEFINER, has the fixed search_path and intended owner, grants app EXECUTE, and withholds PUBLIC EXECUTE.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_application_role_has_no_direct_table_privileges": {
        "id": "SD-05", "scenario": "No direct table privileges",
        "threat": "The application role attempts direct SELECT, INSERT, UPDATE, or DELETE.",
        "expected": "All tested direct table operations are denied.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_app_cannot_assume_owner_roles_and_roles_are_unprivileged": {
        "id": "SD-06", "scenario": "Owner-role escalation denied",
        "threat": "The application role attempts to assume a privileged owner role.",
        "expected": "Owner roles are non-login and unprivileged; role membership and SET ROLE are denied.",
    },
    "test_security_definer_hardening.SecurityDefinerHardeningTests.test_function_owner_default_privileges_do_not_grant_public_execute": {
        "id": "SD-07", "scenario": "Default function grants",
        "threat": "New functions inherit PUBLIC EXECUTE from unsafe default privileges.",
        "expected": "The function owner's schema default privileges do not grant PUBLIC EXECUTE.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_package_function_race_has_exactly_one_winner": {
        "id": "API-10", "scenario": "Package function concurrent race",
        "threat": "Twelve independent clients concurrently attempt to consume one permit through the installed SECURITY DEFINER function.",
        "expected": "Exactly one client receives an accepted result; all other consumers are rejected.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_public_api_first_use_and_replay": {
        "id": "API-01", "scenario": "Public API first use and replay",
        "threat": "A consumer reuses a permit through the installable Python API.",
        "expected": "The first matching consume call returns True; replay returns False.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_public_api_rejects_action_target_and_parameter_mismatch": {
        "id": "API-02", "scenario": "Public API exact binding",
        "threat": "A caller changes action, target, or parameters after permit issuance.",
        "expected": "Each mismatch is rejected and the original exact binding remains consumable.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_public_api_rollback_preserves_permit_and_same_transaction_effect": {
        "id": "API-03", "scenario": "Atomic same-database transaction",
        "threat": "The protected database effect fails after permit consumption but before commit.",
        "expected": "Both the protected effect and permit consumption roll back together.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_executor_role_cannot_access_tables_and_uses_protected_action": {
        "id": "API-04", "scenario": "Executor role boundary",
        "threat": "An executor attempts direct access to the permit table.",
        "expected": "Direct table access is denied while the guarded consume function remains executable.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_issuer_can_revoke_but_executor_cannot_and_revoked_permit_is_rejected": {
        "id": "API-11", "scenario": "Issuer-only permit revocation",
        "threat": "An executor attempts to revoke permits or consume a permit revoked by the trusted issuer.",
        "expected": "The issuer can revoke an unused permit once; the executor cannot revoke it and cannot consume it afterward.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_issuer_can_create_permit_but_executor_cannot": {
        "id": "API-08", "scenario": "Issuer and executor separation",
        "threat": "An executor attempts to mint its own authorization permit.",
        "expected": "The issuer role can insert a permit; the executor role cannot issue but can consume the issued permit.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_issuer_and_executor_roles_are_non_login_and_unprivileged": {
        "id": "API-05", "scenario": "Dedicated non-login group roles",
        "threat": "The gate's issuer or executor permission groups have excessive database attributes.",
        "expected": "All four gate roles are NOLOGIN, non-superuser, and lack database/role creation and RLS bypass privileges.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_protected_action_function_has_fixed_search_path_and_narrow_grants": {
        "id": "API-12", "scenario": "Protected action enforcement boundary",
        "threat": "An executor attempts to bypass the permit gate with direct ledger writes or invoke an unsafe protected action function.",
        "expected": "The executor has no direct ledger INSERT privilege; only the fixed-action SECURITY DEFINER function is executable, with a dedicated owner, fixed search_path, and no PUBLIC EXECUTE.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_package_function_has_fixed_search_path_and_narrow_grants": {
        "id": "API-09", "scenario": "Packaged SECURITY DEFINER configuration",
        "threat": "The installable gate function is created with an unsafe owner, search path, or public execution grant.",
        "expected": "The function is SECURITY DEFINER, owned by the dedicated function role, uses a fixed search_path, grants executor EXECUTE, and withholds PUBLIC EXECUTE.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_parameters_digest_is_stable_and_rejects_non_json_values": {
        "id": "API-06", "scenario": "Deterministic parameter digest",
        "threat": "Equivalent JSON mappings produce inconsistent digests or unsupported values are accepted.",
        "expected": "Key order does not change the digest; non-JSON values are rejected.",
    },
    "test_public_package.PublicPackageIntegrationTests.test_expired_permit_is_rejected": {
        "id": "API-07", "scenario": "Public API expiry",
        "threat": "A caller attempts to consume an expired permit through the public API.",
        "expected": "The database function rejects the expired permit.",
    },
}


class LabResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_results = {}
        self.started_at = {}
        self.passed = 0
        self.run_started_at = None
        self.elapsed_seconds = None

    def startTestRun(self):
        self.run_started_at = time.monotonic()
        super().startTestRun()

    def stopTestRun(self):
        if self.run_started_at is not None:
            self.elapsed_seconds = round(time.monotonic() - self.run_started_at, 4)
        super().stopTestRun()

    @staticmethod
    def _parent(test):
        return getattr(test, "test_case", test)

    def startTest(self, test):
        parent = self._parent(test)
        self.started_at[parent.id()] = time.monotonic()
        self.case_results[parent.id()] = {"status": "RUNNING"}
        super().startTest(test)

    def stopTest(self, test):
        parent = self._parent(test)
        key = parent.id()
        if key in self.started_at:
            self.case_results.setdefault(key, {})["duration_seconds"] = round(
                time.monotonic() - self.started_at.pop(key), 4
            )
        super().stopTest(test)

    def addSuccess(self, test):
        self.passed += 1
        self.case_results[self._parent(test).id()] = {"status": "PASS"}
        super().addSuccess(test)

    def addFailure(self, test, err):
        self.case_results[self._parent(test).id()] = {
            "status": "FAIL", "detail": self._exc_info_to_string(err, test)
        }
        super().addFailure(test, err)

    def addError(self, test, err):
        self.case_results[self._parent(test).id()] = {
            "status": "ERROR", "detail": self._exc_info_to_string(err, test)
        }
        super().addError(test, err)

    def addSkip(self, test, reason):
        self.case_results[self._parent(test).id()] = {
            "status": "SKIP", "detail": reason
        }
        super().addSkip(test, reason)


class LabRunner(unittest.TextTestRunner):
    resultclass = LabResult


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/public-lab-report")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    suite = unittest.defaultTestLoader.discover(
        "tests/public_postgres_lab", pattern="test_*.py"
    )
    tests = list(flatten(suite))
    discovered = {
        f"{test.__class__.__module__}.{test.__class__.__name__}.{test._testMethodName}"
        for test in tests
    }
    unmapped = sorted(discovered - set(CATALOG))
    stale = sorted(set(CATALOG) - discovered)

    pg_version = "unavailable"
    try:
        with psycopg.connect(os.environ["PG_DSN"]) as conn:
            pg_version = conn.execute("SHOW server_version").fetchone()[0]
    except Exception as exc:
        pg_version = f"unavailable ({type(exc).__name__}: {exc})"

    started = datetime.now(timezone.utc)
    runner = LabRunner(verbosity=2)
    result = runner.run(suite)
    elapsed = result.elapsed_seconds

    scenarios = []
    for test_key in sorted(discovered):
        meta = CATALOG.get(test_key, {})
        method = test_key.rsplit(".", 1)[-1]
        observed = result.case_results.get(
            next((test.id() for test in tests
                  if f"{test.__class__.__module__}.{test.__class__.__name__}.{test._testMethodName}" == test_key), ""),
            {"status": "NOT RUN"}
        )
        scenarios.append({
            "test": test_key,
            "scenario_id": meta.get("id", "UNMAPPED"),
            "scenario": meta.get("scenario", method),
            "threat": meta.get("threat", "No catalog entry."),
            "expected": meta.get("expected", "No expected result documented."),
            "actual": observed.get("detail") if observed.get("status") in ("FAIL", "ERROR") else {
                "PASS": "Observed behavior matched all scenario assertions.",
                "SKIP": f"Skipped: {observed.get('detail', 'no reason supplied')}",
                "NOT RUN": "Test did not execute.",
            }.get(observed.get("status"), observed.get("status", "Unknown")),
            "status": observed.get("status", "NOT RUN"),
            "duration_seconds": observed.get("duration_seconds"),
        })

    counts = {
        "passed": result.passed,
        "failed": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "total": result.testsRun,
    }
    overall = "PASS" if result.wasSuccessful() and not unmapped and not stale else "FAIL"
    report = {
        "report_schema": "guardian-public-postgres-lab/v1",
        "scope": "synthetic_public_postgresql_lab_only",
        "generated_at_utc": started.isoformat(),
        "commit": os.environ.get("GITHUB_SHA", "local"),
        "python": platform.python_version(),
        "postgresql": pg_version,
        "duration_seconds": elapsed,
        "overall": overall,
        "counts": counts,
        "catalog_validation": {"unmapped_tests": unmapped, "catalog_entries_without_tests": stale},
        "scenarios": scenarios,
        "limitations": [
            "This report covers only the synthetic public PostgreSQL lab, not Guardian's private implementation.",
            "The client SIGKILL scenario is not a PostgreSQL server crash or storage-failure test.",
            "The toy role-boundary table does not enable RLS; RLS policy correctness is not tested.",
            "No provider delivery, external idempotency, reconciliation, or exactly-once external effect is established.",
            "No production deployment security or certification is established.",
        ],
    }

    json_path = output_dir / "report.json"
    md_path = output_dir / "report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Public PostgreSQL Lab — Test Report", "",
        f"- **Overall:** {overall}",
        f"- **Commit:** `{report['commit']}`",
        f"- **Python:** {report['python']}",
        f"- **PostgreSQL:** {report['postgresql']}",
        f"- **Duration:** {elapsed if elapsed is not None else 'unknown'} seconds",
        f"- **Results:** {counts['passed']} passed, {counts['failed']} failed, {counts['errors']} errors, {counts['skipped']} skipped ({counts['total']} run)",
        "", "This is a report of the synthetic public lab only. It is not a report on Guardian's private implementation.", "",
        "| ID | Scenario | Expected result | Actual result | Status |",
        "|---|---|---|---|---|",
    ]
    for item in scenarios:
        def cell(value):
            return str(value).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {cell(item['scenario_id'])} | {cell(item['scenario'])} | "
            f"{cell(item['expected'])} | {cell(item['actual'])} | **{cell(item['status'])}** |"
        )
    lines += ["", "## Threats represented", ""]
    for item in scenarios:
        lines.append(f"- **{item['scenario_id']} — {item['scenario']}:** {item['threat']}")
    lines += ["", "## Boundaries", ""]
    lines.extend(f"- {limitation}" for limitation in report["limitations"])
    if unmapped or stale:
        lines += ["", "## Catalog validation failure", "",
                  f"- Unmapped tests: {unmapped}", f"- Catalog entries without tests: {stale}"]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nStructured report: {json_path}")
    print(f"Markdown report: {md_path}")
    print(f"Report outcome: {overall}")
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
