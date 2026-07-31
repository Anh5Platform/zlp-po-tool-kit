"""Offline tests for DataHub preview and orchestrator handoff contracts."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from copy import deepcopy
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


preview_module = load_module("build_query_preview", "build_query_preview.py")
handoff_module = load_module("validate_handoff", "validate_handoff.py")


def digest(char: str) -> str:
    return "sha256:" + char * 64


def field(name: str, classification: str = "non_pii") -> dict:
    return {
        "name": name,
        "classification": classification,
        "classification_evidence": f"catalog-evidence:{name}",
    }


def valid_spec() -> dict:
    return {
        "spec_version": 2,
        "business_request_hash": digest("a"),
        "business_question": "Why did conversion change?",
        "decision_supported": "Choose the first driver to investigate.",
        "request_type": "bounded_analysis",
        "grain": "weekly cohort",
        "timezone": "Asia/Ho_Chi_Minh",
        "purpose": "product performance analysis",
        "sources": [
            {
                "dataset_id": "dataset-1",
                "technical_snapshot_id": "technical-1",
                "schema_snapshot_id": "schema-1",
                "alias": "events",
                "path": "catalog-locator-1",
                "partition_style": "date",
                "encryption": "pme",
                "fields": [field("event_date"), field("success")],
            }
        ],
        "partition_scope": ["2026-07-01"],
        "operations": ["grouped_aggregate"],
        "filters": [],
        "joins": [],
        "group_by": ["event_date"],
        "aggregations": [{"function": "sum", "field": "success", "output": "success_total"}],
        "output_fields": ["event_date", "success_total"],
        "delivery_mode": "chat",
        "sample": None,
        "data_handling": {
            "contains_restricted_data": False,
            "authorization_required": False,
            "local_materialization_requested": False,
            "raw_values_in_chat": False,
        },
        "limits": {"max_result_rows": 1000, "max_result_bytes": 1000000},
    }


def valid_handoff(spec: dict | None = None) -> dict:
    spec = deepcopy(spec or valid_spec())
    preview = preview_module.build_preview(spec)
    return {
        "handoff_version": 3,
        "source_skill": "build-datahub-catalog",
        "target_skill": "zalopay-data-analytics",
        "catalog_plan": {
            "decision": "READY",
            "dataset_pins": [
                {
                    "dataset_id": "dataset-1",
                    "technical_snapshot_id": "technical-1",
                    "schema_snapshot_id": "schema-1",
                }
            ],
            "gaps": [],
        },
        "query_preview": preview,
        "approval": {
            "approved": True,
            "approved_by": "analyst-001",
            "approved_at": "2026-07-31T10:00:00+07:00",
            "approved_query_spec_hash": preview["query_spec_hash"],
            "business_request_hash": spec["business_request_hash"],
        },
    }


class QueryPreviewTests(unittest.TestCase):
    def test_aggregate_preview_passes(self) -> None:
        self.assertTrue(preview_module.build_preview(valid_spec())["query_spec_hash"])

    def test_bounded_sample_passes(self) -> None:
        spec = valid_spec()
        spec["request_type"] = "bounded_sample"
        spec["operations"] = ["sample"]
        spec["sample"] = {
            "max_rows": 20,
            "reason": "Validate event semantics.",
            "local_only": True,
        }
        preview = preview_module.build_preview(spec)
        self.assertEqual(preview["preview_version"], 2)

    def test_unbounded_sample_blocks(self) -> None:
        spec = valid_spec()
        spec["request_type"] = "bounded_sample"
        spec["sample"] = {"max_rows": 1000, "reason": "inspect", "local_only": True}
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)

    def test_operation_must_match_request_type(self) -> None:
        spec = valid_spec()
        spec["operations"] = ["sample"]
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)

    def test_pii_source_can_be_previewed_with_authorization_gate(self) -> None:
        spec = valid_spec()
        spec["sources"][0]["fields"][1] = field("user_id", "pii")
        spec["aggregations"][0]["field"] = "user_id"
        spec["data_handling"]["contains_restricted_data"] = True
        spec["data_handling"]["authorization_required"] = True
        self.assertTrue(preview_module.build_preview(spec)["query_spec_hash"])

    def test_pii_without_authorization_gate_blocks(self) -> None:
        spec = valid_spec()
        spec["sources"][0]["fields"][1] = field("user_id", "pii")
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)

    def test_secret_key_blocks(self) -> None:
        spec = valid_spec()
        spec["token"] = "hidden"
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)

    def test_filter_field_requires_catalog_classification(self) -> None:
        spec = valid_spec()
        spec["filters"] = [
            {"field": "unclassified_user_id", "operator": "eq", "value": "user-1"}
        ]
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)

    def test_output_must_be_declared_or_derived(self) -> None:
        spec = valid_spec()
        spec["output_fields"].append("raw_unclassified_value")
        with self.assertRaises(ValueError):
            preview_module.build_preview(spec)


class HandoffTests(unittest.TestCase):
    def test_approved_handoff_passes(self) -> None:
        self.assertEqual(handoff_module.validate_handoff(valid_handoff())["status"], "PASS")

    def test_target_must_be_orchestrator(self) -> None:
        handoff = valid_handoff()
        handoff["target_skill"] = "legacy-executor"
        self.assertEqual(handoff_module.validate_handoff(handoff)["status"], "BLOCKED")

    def test_hash_change_requires_new_approval(self) -> None:
        handoff = valid_handoff()
        handoff["query_preview"]["spec"]["partition_scope"] = ["2026-07-02"]
        self.assertEqual(handoff_module.validate_handoff(handoff)["status"], "BLOCKED")

    def test_human_approval_required(self) -> None:
        handoff = valid_handoff()
        handoff["approval"]["approved_by"] = "agent-1"
        self.assertEqual(handoff_module.validate_handoff(handoff)["status"], "BLOCKED")

    def test_catalog_pins_must_match(self) -> None:
        handoff = valid_handoff()
        handoff["catalog_plan"]["dataset_pins"][0]["schema_snapshot_id"] = "other"
        self.assertEqual(handoff_module.validate_handoff(handoff)["status"], "BLOCKED")

    def test_ready_with_gaps_only_allows_validation(self) -> None:
        handoff = valid_handoff()
        handoff["catalog_plan"]["decision"] = "READY_WITH_GAPS"
        handoff["catalog_plan"]["gaps"] = [{"id": "meaning", "blocking": False}]
        self.assertEqual(handoff_module.validate_handoff(handoff)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
