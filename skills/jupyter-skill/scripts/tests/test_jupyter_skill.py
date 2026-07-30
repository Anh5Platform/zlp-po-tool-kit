#!/usr/bin/env python3
"""Offline tests for Jupyter query, result, and CSV delivery gates."""

from __future__ import annotations

import copy
import csv
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import build_delivery_manifest as manifest_tool  # noqa: E402
import validate_execution_profile as profile_tool  # noqa: E402
import validate_query_plan as plan_tool  # noqa: E402
import validate_result as result_tool  # noqa: E402


def safe_profile() -> dict:
    return {
        "profile_name": "approved-remote-python",
        "kernel_kind": "remote_python",
        "source_kind": "sql_warehouse",
        "read_only_proof": "The approved runtime identity has read-only source access.",
        "classification_source": "Approved data catalogue",
        "max_query_seconds": 300,
        "max_export_rows": 100,
        "max_export_bytes": 1000,
        "cleanup_policy": "retain_shared",
        "artifact_delivery": "Approved local output directory",
    }


def safe_plan() -> dict:
    return {
        "business_question": "How did approved events change by week?",
        "decision_supported": "Decide whether deeper investigation is needed.",
        "source": "approved_product_events",
        "time_range": {"from": "2026-01-01", "to": "2026-01-31"},
        "grain": "week",
        "timezone": "UTC",
        "profile_name": "approved-remote-python",
        "analysis_scope": "population",
        "pii_policy": "deny",
        "columns": [
            {
                "name": "event_week",
                "classification": "non_pii",
                "classification_source": "approved catalogue",
                "uses": ["select", "group_by", "output"],
            },
            {
                "name": "event_count",
                "classification": "non_pii",
                "classification_source": "derived aggregate",
                "uses": ["select", "output"],
            },
        ],
        "filters": [],
        "joins": [],
        "expected_output_rows": 5,
        "max_export_rows": 100,
        "max_export_bytes": 1000,
        "output_format": "csv",
    }


def safe_summary() -> dict:
    return {
        "row_count": 2,
        "estimated_csv_bytes": 100,
        "columns": [
            {
                "name": "event_week",
                "classification": "non_pii",
                "classification_source": "approved catalogue",
            },
            {
                "name": "event_count",
                "classification": "non_pii",
                "classification_source": "derived aggregate",
            },
        ],
        "null_counts": {"event_week": 0},
        "duplicate_key_count": 0,
        "domain_violation_counts": {},
        "reconciliation": {"status": "pass", "delta": 0},
        "freshness": {"status": "pass"},
        "is_truncated": False,
    }


def expectations() -> dict:
    return {
        "max_export_rows": 100,
        "max_export_bytes": 1000,
        "required_columns": ["event_week", "event_count"],
        "non_null_columns": ["event_week"],
        "require_unique_key": True,
    }


def delivery_input(path: Path) -> dict:
    return {
        "artifact_path": str(path),
        "business_question": "How did approved events change by week?",
        "decision_supported": "Decide whether deeper investigation is needed.",
        "source": "approved_product_events",
        "partitions": ["2026-01"],
        "grain": "week",
        "timezone": "UTC",
        "query_summary": "Count approved events by week.",
        "limitations": [],
        "unresolved_questions": [],
    }


def write_csv(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["event_week", "event_count"])
        writer.writerow(["2026-W01", "10"])
        writer.writerow(["2026-W02", "12"])


class ExecutionProfileTests(unittest.TestCase):
    def test_safe_profile_passes(self) -> None:
        report = profile_tool.validate_profile(safe_profile())
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["profile_allowed"])

    def test_missing_read_only_proof_fails(self) -> None:
        profile = safe_profile()
        profile["read_only_proof"] = ""
        report = profile_tool.validate_profile(profile)
        self.assertEqual(report["status"], "FAIL")

    def test_credential_key_blocks(self) -> None:
        profile = safe_profile()
        profile["access_token"] = "not-a-real-value"
        report = profile_tool.validate_profile(profile)
        self.assertEqual(report["status"], "BLOCKED")

    def test_private_network_value_blocks(self) -> None:
        profile = safe_profile()
        profile["artifact_delivery"] = "private address " + ".".join(["10", "1", "2", "3"])
        report = profile_tool.validate_profile(profile)
        self.assertEqual(report["status"], "BLOCKED")


class QueryPlanTests(unittest.TestCase):
    def test_safe_non_pii_plan_passes(self) -> None:
        report = plan_tool.validate_plan(safe_plan(), safe_profile())
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["query_allowed"])

    def test_pii_classification_blocks(self) -> None:
        plan = safe_plan()
        plan["columns"][0]["classification"] = "pii"
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["query_allowed"])

    def test_unknown_classification_blocks(self) -> None:
        plan = safe_plan()
        plan["columns"][0]["classification"] = "unknown"
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")

    def test_missing_classification_evidence_blocks(self) -> None:
        plan = safe_plan()
        plan["columns"][0]["classification_source"] = ""
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")

    def test_suspicious_field_blocks_even_if_labelled_non_pii(self) -> None:
        plan = safe_plan()
        plan["columns"][0]["name"] = "customer_id"
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("SUSPICIOUS_PII_FIELD", {item["code"] for item in report["findings"]})

    def test_undeclared_filter_field_blocks(self) -> None:
        plan = safe_plan()
        plan["filters"] = [{"column": "hidden_field", "operator": "eq", "value": "x"}]
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("UNDECLARED_FILTER_FIELD", {item["code"] for item in report["findings"]})

    def test_filter_value_without_non_pii_evidence_blocks(self) -> None:
        plan = safe_plan()
        plan["filters"] = [
            {"column": "event_week", "operator": "eq", "value": "2026-W01"}
        ]
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn(
            "PII_OR_UNCLASSIFIED_FILTER_VALUE",
            {item["code"] for item in report["findings"]},
        )

    def test_filter_value_with_non_pii_evidence_passes(self) -> None:
        plan = safe_plan()
        plan["filters"] = [
            {
                "column": "event_week",
                "operator": "eq",
                "value": "2026-W01",
                "value_classification": "non_pii",
                "classification_source": "approved catalogue",
            }
        ]
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "PASS")

    def test_undeclared_join_field_blocks(self) -> None:
        plan = safe_plan()
        plan["joins"] = [{"left_column": "event_week", "right_column": "user_id"}]
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("UNDECLARED_JOIN_FIELD", {item["code"] for item in report["findings"]})

    def test_expected_rows_above_limit_blocks_before_query(self) -> None:
        plan = safe_plan()
        plan["expected_output_rows"] = 101
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["query_allowed"])

    def test_expected_bytes_above_limit_blocks_before_query(self) -> None:
        plan = safe_plan()
        plan["expected_output_bytes"] = 1001
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")

    def test_missing_profile_blocks(self) -> None:
        report = plan_tool.validate_plan(safe_plan())
        self.assertEqual(report["status"], "BLOCKED")

    def test_plan_cannot_raise_profile_row_limit(self) -> None:
        plan = safe_plan()
        plan["max_export_rows"] = 1000
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn(
            "PROFILE_ROW_LIMIT_MISMATCH",
            {item["code"] for item in report["findings"]},
        )

    def test_plan_profile_name_must_match(self) -> None:
        plan = safe_plan()
        plan["profile_name"] = "different-profile"
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")

    def test_individual_scope_blocks_even_with_non_pii_output(self) -> None:
        plan = safe_plan()
        plan["analysis_scope"] = "individual"
        report = plan_tool.validate_plan(plan, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn(
            "INDIVIDUAL_OR_UNKNOWN_SCOPE",
            {item["code"] for item in report["findings"]},
        )


class ResultValidationTests(unittest.TestCase):
    def test_valid_result_within_limits_passes(self) -> None:
        report = result_tool.validate_result(safe_summary(), expectations(), safe_profile())
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["csv_allowed"])

    def test_row_limit_blocks_csv(self) -> None:
        summary = safe_summary()
        summary["row_count"] = 101
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["csv_allowed"])
        messages = " ".join(item["message"] for item in report["findings"])
        self.assertIn("a CSV file cannot be created", messages)

    def test_byte_limit_blocks_csv(self) -> None:
        summary = safe_summary()
        summary["estimated_csv_bytes"] = 1001
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["csv_allowed"])

    def test_pii_output_blocks_csv(self) -> None:
        summary = safe_summary()
        summary["columns"][0]["name"] = "email"
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["csv_allowed"])

    def test_missing_required_column_fails(self) -> None:
        expected = expectations()
        expected["required_columns"].append("missing_metric")
        report = result_tool.validate_result(safe_summary(), expected, safe_profile())
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["csv_allowed"])

    def test_truncated_result_fails(self) -> None:
        summary = safe_summary()
        summary["is_truncated"] = True
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["csv_allowed"])

    def test_null_requirement_fails(self) -> None:
        summary = safe_summary()
        summary["null_counts"]["event_week"] = 1
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "FAIL")

    def test_duplicate_key_fails(self) -> None:
        summary = safe_summary()
        summary["duplicate_key_count"] = 1
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "FAIL")

    def test_freshness_warning_requires_approval_later(self) -> None:
        summary = safe_summary()
        summary["freshness"]["status"] = "warning"
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        self.assertEqual(report["status"], "WARNING")
        self.assertTrue(report["csv_allowed"])

    def test_result_expectations_cannot_raise_profile_byte_limit(self) -> None:
        expected = expectations()
        expected["max_export_bytes"] = 10000
        report = result_tool.validate_result(safe_summary(), expected, safe_profile())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["csv_allowed"])


class DeliveryManifestTests(unittest.TestCase):
    def test_valid_csv_builds_manifest(self) -> None:
        report = result_tool.validate_result(safe_summary(), expectations(), safe_profile())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(path)
            manifest = manifest_tool.build_manifest(report, delivery_input(path))
        self.assertEqual(manifest["row_count"], 2)
        self.assertEqual(manifest["columns"], ["event_week", "event_count"])
        self.assertEqual(len(manifest["sha256"]), 64)

    def test_warning_cannot_deliver_without_explicit_approval(self) -> None:
        summary = safe_summary()
        summary["freshness"]["status"] = "warning"
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(path)
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                manifest_tool.build_manifest(report, delivery_input(path))
            manifest = manifest_tool.build_manifest(
                report, delivery_input(path), approve_warnings=True
            )
        self.assertEqual(manifest["validation_status"], "WARNING")

    def test_blocked_result_cannot_be_overridden(self) -> None:
        summary = safe_summary()
        summary["row_count"] = 101
        report = result_tool.validate_result(summary, expectations(), safe_profile())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(path)
            with self.assertRaisesRegex(ValueError, "non-overridable"):
                manifest_tool.build_manifest(
                    report, delivery_input(path), approve_warnings=True
                )

    def test_manifest_rejects_row_count_mismatch(self) -> None:
        report = result_tool.validate_result(safe_summary(), expectations(), safe_profile())
        report = copy.deepcopy(report)
        report["row_count"] = 3
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(path)
            with self.assertRaisesRegex(ValueError, "row count"):
                manifest_tool.build_manifest(report, delivery_input(path))

    def test_manifest_rejects_sample_input(self) -> None:
        report = result_tool.validate_result(safe_summary(), expectations(), safe_profile())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(path)
            delivery = delivery_input(path)
            delivery["row_sample"] = [{"event_week": "2026-W01"}]
            with self.assertRaisesRegex(ValueError, "prohibited"):
                manifest_tool.build_manifest(report, delivery)


if __name__ == "__main__":
    unittest.main()
