"""Offline tests for the governed DataHub-to-Jupyter handoff."""

from __future__ import annotations

import copy
import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import validate_handoff as handoff_tool  # noqa: E402
import build_query_preview as preview_tool  # noqa: E402


def safe_handoff() -> dict:
    dataset_ids = [
        "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)",
        "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.right,PROD)",
    ]
    technical_ids = ["example.left@technical:v1", "example.right@technical:v1"]
    schema_ids = ["example.left@schema:v1", "example.right@schema:v1"]
    relationships = ["relationship:example-left-right:v1"]
    operations = ["join_coverage", "join_cardinality"]
    sources = [
        {
            "dataset_id": dataset_ids[0],
            "technical_snapshot_id": technical_ids[0],
            "schema_snapshot_id": schema_ids[0],
            "alias": "left_source",
            "path": "hdfs://cluster/example/left",
            "partition_style": "ym_ymd",
            "encryption": "plain",
            "fields": ["join_key"],
        },
        {
            "dataset_id": dataset_ids[1],
            "technical_snapshot_id": technical_ids[1],
            "schema_snapshot_id": schema_ids[1],
            "alias": "right_source",
            "path": "hdfs://cluster/example/right",
            "partition_style": "ym_ymd",
            "encryption": "plain",
            "fields": ["join_key"],
        },
    ]
    preview_spec = {
        "request_type": "bounded_validation",
        "business_question": "Does the proposed join have sufficient aggregate coverage?",
        "decision_supported": "Decide whether the relationship can proceed to human review.",
        "grain": "one aggregate row per partition",
        "timezone": "UTC",
        "profile_name": "approved-remote-python",
        "delivery_mode": "chat",
        "chat_row_limit": 20,
        "aggregate_only": True,
        "row_samples": False,
        "operations": operations,
        "partition_scope": [{"date": "2026-01-01"}, {"date": "2026-01-02"}],
        "sources": sources,
        "relationship_ids": relationships,
        "filters": [],
        "joins": [
            {
                "left_alias": "left_source",
                "left_column": "join_key",
                "right_alias": "right_source",
                "right_column": "join_key",
                "how": "inner",
            }
        ],
        "group_by": [],
        "aggregations": [{"function": "count", "column": "*", "alias": "matched_count"}],
        "output_fields": ["matched_count"],
        "privacy_controls": ["Return aggregate counts and rates only."],
    }
    preview = preview_tool.build_preview(preview_spec)
    query_hash = preview["query_spec_hash"]
    execution_request = copy.deepcopy(preview_spec)
    execution_request["query_spec_hash"] = query_hash
    execution_request["authorised_executor"] = "approved-remote-python"
    return {
        "handoff_version": 2,
        "source_skill": "build-datahub-catalog",
        "executor_skill": "jupyter-skill",
        "catalog_plan": {
            "decision": "READY_WITH_GAPS",
            "execution_mode": "validation_only",
            "business_question": "Does the proposed join have sufficient aggregate coverage?",
            "grain": "one aggregate row per partition",
            "time_range": {
                "start": "2026-01-01",
                "end": "2026-01-02",
                "timezone": "UTC",
            },
            "blocked_claims": ["Business meaning still requires documentation review."],
        },
        "approval": {
            "approved": True,
            "approved_by": "human-reviewer",
            "approved_at": "2026-01-03T10:00:00Z",
            "approved_query_spec_hash": query_hash,
        },
        "query_preview": preview,
        "execution_request": execution_request,
        "query_plan": {
            "business_question": "Does the proposed join have sufficient aggregate coverage?",
            "decision_supported": "Decide whether the relationship can proceed to human review.",
            "source": "approved pinned sources in catalog_handoff",
            "time_range": {"from": "2026-01-01", "to": "2026-01-02"},
            "grain": "one aggregate row per partition",
            "timezone": "UTC",
            "profile_name": "approved-remote-python",
            "analysis_scope": "population",
            "pii_policy": "deny",
            "columns": [
                {
                    "name": "left_join_key",
                    "classification": "non_pii",
                    "classification_source": "accepted catalog evidence",
                    "uses": ["join"],
                },
                {
                    "name": "right_join_key",
                    "classification": "non_pii",
                    "classification_source": "accepted catalog evidence",
                    "uses": ["join"],
                },
                {
                    "name": "matched_count",
                    "classification": "non_pii",
                    "classification_source": "derived aggregate",
                    "uses": ["select", "output"],
                },
            ],
            "filters": [],
            "joins": [
                {"left_column": "left_join_key", "right_column": "right_join_key"}
            ],
            "expected_output_rows": 2,
            "max_export_rows": 100,
            "max_export_bytes": 10000,
            "output_format": "csv",
            "catalog_handoff": {
                "query_spec_hash": query_hash,
                "operations": operations,
                "delivery_mode": "chat",
                "dataset_ids": dataset_ids,
                "technical_snapshot_ids": technical_ids,
                "schema_snapshot_ids": schema_ids,
                "relationship_ids": relationships,
                "source_field_bindings": [
                    {
                        "dataset_id": dataset_ids[0],
                        "schema_snapshot_id": schema_ids[0],
                        "field": "join_key",
                        "query_column": "left_join_key",
                    },
                    {
                        "dataset_id": dataset_ids[1],
                        "schema_snapshot_id": schema_ids[1],
                        "field": "join_key",
                        "query_column": "right_join_key",
                    },
                ],
            },
        },
    }


def safe_profile() -> dict:
    return {
        "profile_name": "approved-remote-python",
        "kernel_kind": "remote_python",
        "source_kind": "hdfs",
        "read_only_proof": "The approved runtime identity has read-only source access.",
        "classification_source": "Approved private catalog",
        "max_query_seconds": 300,
        "max_export_rows": 100,
        "max_export_bytes": 10000,
        "cleanup_policy": "retain_shared",
        "artifact_delivery": "Approved local output directory",
    }


def load_jupyter_validator():
    script = SCRIPTS.parents[1] / "jupyter-skill" / "scripts" / "validate_query_plan.py"
    specification = importlib.util.spec_from_file_location("jupyter_validate_query_plan", script)
    if specification is None or specification.loader is None:
        raise RuntimeError("cannot load jupyter-skill query-plan validator")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


class HandoffValidationTests(unittest.TestCase):
    def test_safe_handoff_and_jupyter_plan_pass(self) -> None:
        handoff = safe_handoff()
        report = handoff_tool.validate_handoff(handoff)
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["handoff_allowed"])

        jupyter_validator = load_jupyter_validator()
        jupyter_report = jupyter_validator.validate_plan(handoff["query_plan"], safe_profile())
        self.assertEqual(jupyter_report["status"], "PASS")

    def test_not_ready_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["catalog_plan"]["decision"] = "NOT_READY"
        report = handoff_tool.validate_handoff(handoff)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("CATALOG_NOT_EXECUTABLE", {item["code"] for item in report["findings"]})

    def test_missing_or_non_human_approval_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["approval"]["approved"] = False
        handoff["approval"]["approved_by"] = "ai-agent"
        report = handoff_tool.validate_handoff(handoff)
        codes = {item["code"] for item in report["findings"]}
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("APPROVAL_REQUIRED", codes)
        self.assertIn("HUMAN_APPROVER_REQUIRED", codes)

    def test_row_samples_and_non_aggregate_output_block(self) -> None:
        handoff = safe_handoff()
        handoff["execution_request"]["row_samples"] = True
        handoff["execution_request"]["aggregate_only"] = False
        report = handoff_tool.validate_handoff(handoff)
        codes = {item["code"] for item in report["findings"]}
        self.assertIn("ROW_SAMPLES_FORBIDDEN", codes)
        self.assertIn("AGGREGATE_ONLY_REQUIRED", codes)

    def test_unsupported_operation_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["execution_request"]["operations"] = ["calculate_weekly_active_users"]
        handoff["query_plan"]["catalog_handoff"]["operations"] = [
            "calculate_weekly_active_users"
        ]
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("OPERATION_NOT_ALLOWED", {item["code"] for item in report["findings"]})

    def test_bounded_analysis_on_ready_catalog_passes(self) -> None:
        handoff = safe_handoff()
        spec = copy.deepcopy(handoff["query_preview"]["spec"])
        spec["request_type"] = "bounded_analysis"
        spec["operations"] = ["count", "grouped_aggregate"]
        spec["joins"] = []
        spec["sources"] = [spec["sources"][0]]
        spec["relationship_ids"] = []
        spec["group_by"] = ["event_date"]
        spec["output_fields"] = ["event_date", "event_count"]
        spec["aggregations"] = [
            {"function": "count", "column": "*", "alias": "event_count"}
        ]
        spec["sources"][0]["fields"] = ["event_date"]
        preview = preview_tool.build_preview(spec)
        handoff["catalog_plan"]["decision"] = "READY"
        handoff["query_preview"] = preview
        handoff["execution_request"] = copy.deepcopy(spec)
        handoff["execution_request"]["query_spec_hash"] = preview["query_spec_hash"]
        handoff["execution_request"]["authorised_executor"] = "approved-remote-python"
        handoff["approval"]["approved_query_spec_hash"] = preview["query_spec_hash"]
        handoff["query_plan"]["catalog_handoff"].update(
            {
                "query_spec_hash": preview["query_spec_hash"],
                "operations": spec["operations"],
                "dataset_ids": [
                    "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)"
                ],
                "technical_snapshot_ids": ["example.left@technical:v1"],
                "schema_snapshot_ids": ["example.left@schema:v1"],
                "relationship_ids": [],
                "source_field_bindings": [
                    {
                        "dataset_id": (
                            "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)"
                        ),
                        "schema_snapshot_id": "example.left@schema:v1",
                        "field": "event_date",
                        "query_column": "event_date",
                    }
                ],
            }
        )
        handoff["query_plan"]["columns"] = [
            {
                "name": "event_date",
                "classification": "non_pii",
                "classification_source": "accepted catalog evidence",
                "uses": ["select", "group_by"],
            },
            {
                "name": "event_count",
                "classification": "non_pii",
                "classification_source": "derived aggregate",
                "uses": ["select", "output"],
            },
        ]
        handoff["query_plan"]["joins"] = []
        report = handoff_tool.validate_handoff(handoff)
        self.assertEqual(report["status"], "PASS", report)

    def test_analysis_requires_ready_catalog(self) -> None:
        handoff = safe_handoff()
        handoff["execution_request"]["request_type"] = "bounded_analysis"
        handoff["execution_request"]["operations"] = ["count"]
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("EXECUTION_MODE_INVALID", {item["code"] for item in report["findings"]})

    def test_approval_hash_mismatch_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["approval"]["approved_query_spec_hash"] = "sha256:" + ("b" * 64)
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("APPROVAL_HASH_MISMATCH", {item["code"] for item in report["findings"]})

    def test_hash_and_pin_mismatch_block(self) -> None:
        handoff = safe_handoff()
        handoff["query_plan"]["catalog_handoff"]["query_spec_hash"] = "sha256:" + ("b" * 64)
        handoff["query_plan"]["catalog_handoff"]["schema_snapshot_ids"] = ["wrong-schema"]
        report = handoff_tool.validate_handoff(handoff)
        mismatch_count = sum(
            item["code"] == "HANDOFF_PIN_MISMATCH" for item in report["findings"]
        )
        self.assertGreaterEqual(mismatch_count, 2)

    def test_missing_source_field_mapping_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["query_plan"]["catalog_handoff"]["source_field_bindings"][0][
            "query_column"
        ] = "missing_join_key"
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn(
            "SOURCE_FIELD_MAPPING_MISSING", {item["code"] for item in report["findings"]}
        )

    def test_ambiguous_binding_for_same_named_join_fields_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["query_plan"]["catalog_handoff"]["source_field_bindings"][1][
            "query_column"
        ] = "left_join_key"
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn(
            "SOURCE_FIELD_BINDING_AMBIGUOUS",
            {item["code"] for item in report["findings"]},
        )

    def test_non_pii_field_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["query_plan"]["columns"][0]["classification"] = "internal_identifier"
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("NON_PII_REQUIRED", {item["code"] for item in report["findings"]})

    def test_executor_mismatch_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["query_plan"]["profile_name"] = "different-profile"
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("EXECUTOR_MISMATCH", {item["code"] for item in report["findings"]})

    def test_prohibited_secret_or_sample_key_blocks(self) -> None:
        handoff = copy.deepcopy(safe_handoff())
        handoff["query_plan"]["credential"] = "placeholder-value"
        report = handoff_tool.validate_handoff(handoff)
        self.assertIn("PROHIBITED_CONTENT", {item["code"] for item in report["findings"]})


class QueryPreviewTests(unittest.TestCase):
    def test_query_change_produces_new_hash(self) -> None:
        handoff = safe_handoff()
        original = handoff["query_preview"]
        changed_spec = copy.deepcopy(original["spec"])
        changed_spec["partition_scope"] = [{"date": "2026-01-02"}]
        changed = preview_tool.build_preview(changed_spec)
        self.assertNotEqual(original["query_spec_hash"], changed["query_spec_hash"])

    def test_secret_key_is_rejected_before_preview(self) -> None:
        handoff = safe_handoff()
        spec = copy.deepcopy(handoff["query_preview"]["spec"])
        spec["token"] = "placeholder"
        with self.assertRaisesRegex(ValueError, "prohibited"):
            preview_tool.build_preview(spec)

    def test_chat_limit_is_bounded(self) -> None:
        handoff = safe_handoff()
        spec = copy.deepcopy(handoff["query_preview"]["spec"])
        spec["chat_row_limit"] = 101
        with self.assertRaisesRegex(ValueError, "chat_row_limit"):
            preview_tool.build_preview(spec)


if __name__ == "__main__":
    unittest.main()
