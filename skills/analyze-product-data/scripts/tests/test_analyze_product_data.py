"""Offline tests for the product-analysis orchestration gates."""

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


request_validator = load_module("validate_analysis_request", "validate_analysis_request.py")
state_validator = load_module("validate_analysis_state", "validate_analysis_state.py")


def digest(character: str) -> str:
    return "sha256:" + character * 64


def valid_request(mode: str = "diagnose_metric", data_required: bool = True) -> dict:
    return {
        "version": 1,
        "request_id": "req-001",
        "mode": mode,
        "decision": "Choose which conversion driver to investigate first.",
        "audience": "Product lead",
        "business_question": "Why did weekly conversion change?",
        "analysis_scope": "population",
        "grain": "weekly product cohort",
        "timezone": "UTC",
        "time_range": {"start": "2026-01-01", "end": "2026-01-31"},
        "metric_definitions": [
            {
                "name": "conversion_rate",
                "formula": "successful_outcomes / eligible_attempts",
                "grain": "weekly product cohort",
            }
        ],
        "blocking_open_questions": [],
        "data_required": data_required,
        "output_mode": "chat",
    }


def approval(approved_hash: str, request_hash: str) -> dict:
    return {
        "principal": {"type": "human", "id": "reviewer-001"},
        "timestamp": "2026-01-31T10:00:00+00:00",
        "approved_hash": approved_hash,
        "business_request_hash": request_hash,
        "rationale": "Approved bounded aggregate for the stated decision.",
    }


def evidence(evidence_id: str, subject: str) -> dict:
    return {
        "evidence_id": evidence_id,
        "authority": "approved-catalog",
        "revision": "rev-1",
        "observed_at": "2026-01-31T09:00:00+00:00",
        "content_hash": digest("9"),
        "subject": subject,
        "classification": "non_pii",
    }


def valid_delivered_state(data_required: bool = True, output_mode: str = "chat") -> dict:
    request = valid_request(
        "diagnose_metric" if data_required else "design_measurement",
        data_required,
    )
    request["output_mode"] = "measurement_spec" if not data_required else output_mode
    request_hash = request_validator.canonical_hash(request)
    preview = {
        "business_request_hash": request_hash,
        "sources": ["dataset:snapshot-1"],
        "partitions": ["2026-01"],
        "fields": [
            "week",
            "completed",
            "eligible",
            "completed_total",
            "eligible_total",
        ],
        "request_type": "bounded_analysis",
        "aggregate_only": True,
        "filters": [],
        "joins": [],
        "groupings": ["week"],
        "aggregations": [
            {"output": "completed_total", "function": "sum", "field": "completed"},
            {"output": "eligible_total", "function": "sum", "field": "eligible"},
        ],
        "sorts": [],
        "output_fields": ["week", "completed_total", "eligible_total"],
        "limits": {"max_export_rows": 1000, "max_export_bytes": 1000000},
        "delivery_mode": request["output_mode"],
    }
    query_hash = request_validator.canonical_hash(preview)
    manifest = {
        "query_spec_hash": query_hash,
        "business_request_hash": request_hash,
        "fields": [
            {
                "name": "week",
                "uses": ["select", "group", "output"],
                "classification": "non_pii",
                "evidence": evidence("classification:week", "week"),
            },
            {
                "name": "completed",
                "uses": ["select", "calculate"],
                "classification": "non_pii",
                "evidence": evidence("classification:completed", "completed"),
            },
            {
                "name": "eligible",
                "uses": ["select", "calculate"],
                "classification": "non_pii",
                "evidence": evidence("classification:eligible", "eligible"),
            },
            {
                "name": "completed_total",
                "uses": ["select", "output"],
                "classification": "non_pii",
                "evidence": evidence("classification:completed-total", "completed_total"),
            },
            {
                "name": "eligible_total",
                "uses": ["select", "output"],
                "classification": "non_pii",
                "evidence": evidence("classification:eligible-total", "eligible_total"),
            },
        ],
    }
    result_hash = digest("a")
    validation_hash = digest("b")
    return {
        "version": 1,
        "request_id": request["request_id"],
        "request": request,
        "business_request_hash": request_hash,
        "stage": "delivered",
        "blocking_open_questions": 0,
        "facts": [],
        "assumptions": [],
        "hypotheses": [],
        "open_questions": [],
        "safety": {
            "scope": request["analysis_scope"],
            "secrets_detected": False,
            "classification_manifest": manifest,
            "classification_manifest_hash": request_validator.canonical_hash(manifest),
        },
        "sourcing": {
            "status": "READY",
            "dataset_pins": ["dataset:snapshot-1"],
            "gaps": [],
        },
        "query": {
            "preview": preview,
            "query_spec_hash": query_hash,
            "accessed_fields": [
                "week",
                "completed",
                "eligible",
                "completed_total",
                "eligible_total",
            ],
            "human_approval": approval(query_hash, request_hash),
        },
        "execution": {
            "status": "COMPLETE",
            "query_spec_hash": query_hash,
            "run_id": "run-001",
            "source_pins": ["dataset:snapshot-1"],
            "source_match_count": 100,
            "result_count": 4,
            "is_truncated": False,
            "pagination_complete": True,
            "estimated_output_bytes": 2048,
            "max_export_rows": 1000,
            "max_export_bytes": 1000000,
            "csv_eligible": True,
            "started_at": "2026-01-31T10:01:00+00:00",
            "finished_at": "2026-01-31T10:02:00+00:00",
            "result_artifact_hash": result_hash,
        },
        "validation": {
            "status": "PASS",
            "business_request_hash": request_hash,
            "query_spec_hash": query_hash,
            "result_artifact_hash": result_hash,
            "validation_report_hash": validation_hash,
            "csv_eligible": True,
        },
        "delivery": {
            "status": "COMPLETE",
            "mode": request["output_mode"],
            "delivered_at": "2026-01-31T10:03:00+00:00",
            "artifact_hash": digest("c"),
            "validation_report_hash": validation_hash,
            "provenance": {
                "source_pins": ["dataset:snapshot-1"],
                "business_request_hash": request_hash,
                "query_spec_hash": query_hash,
                "result_artifact_hash": result_hash,
                "validation_report_hash": validation_hash,
            },
        },
    }


def valid_no_query_state() -> dict:
    state = valid_delivered_state(False)
    state["safety"] = {
        "scope": "population",
        "secrets_detected": False,
    }
    state["sourcing"] = {}
    state["query"] = {}
    state["execution"] = {}
    state["validation"] = {
        "status": "PASS",
        "business_request_hash": state["business_request_hash"],
        "validation_report_hash": digest("d"),
    }
    state["delivery"] = {
        "status": "COMPLETE",
        "mode": "measurement_spec",
        "delivered_at": "2026-01-31T10:03:00+00:00",
        "artifact_hash": digest("e"),
        "validation_report_hash": digest("d"),
        "provenance": {
            "business_request_hash": state["business_request_hash"],
            "validation_report_hash": digest("d"),
        },
    }
    return state


def rebind_query(state: dict) -> None:
    query_hash = request_validator.canonical_hash(state["query"]["preview"])
    state["query"]["query_spec_hash"] = query_hash
    state["query"]["human_approval"] = approval(query_hash, state["business_request_hash"])
    manifest = state["safety"]["classification_manifest"]
    manifest["query_spec_hash"] = query_hash
    state["safety"]["classification_manifest_hash"] = request_validator.canonical_hash(manifest)
    state["execution"]["query_spec_hash"] = query_hash
    state["validation"]["query_spec_hash"] = query_hash
    state["delivery"]["provenance"]["query_spec_hash"] = query_hash


class RequestTests(unittest.TestCase):
    def test_data_backed_request_passes(self) -> None:
        report = request_validator.validate_request(valid_request())
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["readiness"], "READY_FOR_SOURCING")
        self.assertTrue(state_validator.valid_hash(report["business_request_hash"]))

    def test_design_measurement_can_skip_query(self) -> None:
        request = valid_request("design_measurement", False)
        request["output_mode"] = "measurement_spec"
        report = request_validator.validate_request(request)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["readiness"], "READY_FOR_MEASUREMENT_DESIGN")

    def test_no_query_csv_blocks(self) -> None:
        request = valid_request("design_measurement", False)
        request["output_mode"] = "csv"
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")

    def test_diagnosis_cannot_claim_no_data_required(self) -> None:
        report = request_validator.validate_request(valid_request("diagnose_metric", False))
        self.assertEqual(report["status"], "BLOCKED")

    def test_missing_metric_formula_blocks(self) -> None:
        request = valid_request()
        request["metric_definitions"][0]["formula"] = ""
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")

    def test_unresolved_blocking_question_blocks(self) -> None:
        request = valid_request()
        request["blocking_open_questions"] = [
            {"id": "denominator", "question": "Confirm denominator", "resolved": False}
        ]
        report = request_validator.validate_request(request)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["readiness"], "NEEDS_CLARIFICATION")

    def test_resolved_question_requires_resolution_evidence(self) -> None:
        request = valid_request()
        request["blocking_open_questions"] = [
            {"id": "denominator", "question": "Confirm denominator", "resolved": True}
        ]
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")

    def test_individual_scope_blocks(self) -> None:
        request = valid_request()
        request["analysis_scope"] = "individual"
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")


class StateTests(unittest.TestCase):
    def test_complete_data_backed_delivery_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_delivered_state())["status"], "PASS")

    def test_forged_no_query_readout_blocks(self) -> None:
        state = valid_no_query_state()
        state["request"]["mode"] = "build_readout"
        state["business_request_hash"] = request_validator.canonical_hash(state["request"])
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_preview_hash_mismatch_blocks(self) -> None:
        state = valid_delivered_state()
        state["query"]["query_spec_hash"] = digest("f")
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_missing_human_approval_blocks(self) -> None:
        state = valid_delivered_state()
        state["query"]["human_approval"] = {}
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_fake_approval_timestamp_blocks(self) -> None:
        state = valid_delivered_state()
        state["query"]["human_approval"]["timestamp"] = "not-a-time"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_classification_manifest_must_cover_accessed_fields(self) -> None:
        state = valid_delivered_state()
        state["query"]["accessed_fields"].append("country")
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_pii_classification_blocks(self) -> None:
        state = valid_delivered_state()
        manifest = state["safety"]["classification_manifest"]
        manifest["fields"][0]["classification"] = "pii"
        state["safety"]["classification_manifest_hash"] = request_validator.canonical_hash(manifest)
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_secret_string_does_not_bypass_boolean_gate(self) -> None:
        state = valid_delivered_state()
        state["safety"]["secrets_detected"] = "yes"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_missing_downstream_hash_blocks(self) -> None:
        state = valid_delivered_state()
        del state["validation"]["query_spec_hash"]
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_bool_result_count_blocks(self) -> None:
        state = valid_delivered_state()
        state["execution"]["result_count"] = True
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_truncated_result_blocks_delivery(self) -> None:
        state = valid_delivered_state(output_mode="csv")
        state["execution"]["is_truncated"] = True
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_oversized_csv_blocks_delivery(self) -> None:
        state = valid_delivered_state(output_mode="csv")
        state["execution"]["result_count"] = 1001
        state["execution"]["csv_eligible"] = False
        state["validation"]["csv_eligible"] = False
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_missing_structured_provenance_blocks(self) -> None:
        state = valid_delivered_state()
        state["delivery"]["provenance"] = {}
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_delivery_mode_change_blocks(self) -> None:
        state = valid_delivered_state()
        state["delivery"]["mode"] = "csv"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_execution_before_approval_blocks(self) -> None:
        state = valid_delivered_state()
        state["execution"]["started_at"] = "2026-01-31T09:59:00+00:00"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_duplicate_classification_field_blocks(self) -> None:
        state = valid_delivered_state()
        manifest = state["safety"]["classification_manifest"]
        manifest["fields"].append(deepcopy(manifest["fields"][0]))
        state["safety"]["classification_manifest_hash"] = request_validator.canonical_hash(manifest)
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_malformed_nested_object_returns_controlled_block(self) -> None:
        state = valid_delivered_state()
        state["execution"] = []
        report = state_validator.validate_state(state)
        self.assertEqual(report["status"], "BLOCKED")

    def test_blocking_catalog_gap_blocks(self) -> None:
        state = valid_delivered_state()
        state["sourcing"]["status"] = "READY_WITH_GAPS"
        state["sourcing"]["gaps"] = [{"id": "schema", "blocking": True}]
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_nonblocking_gap_requires_bound_approval(self) -> None:
        state = valid_delivered_state()
        gaps = [{"id": "freshness-note", "blocking": False}]
        state["sourcing"]["status"] = "READY_WITH_GAPS"
        state["sourcing"]["gaps"] = gaps
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_nonblocking_gap_with_bound_approval_passes(self) -> None:
        state = valid_delivered_state()
        gaps = [{"id": "freshness-note", "blocking": False}]
        state["sourcing"]["status"] = "READY_WITH_GAPS"
        state["sourcing"]["gaps"] = gaps
        state["sourcing"]["gap_approval"] = approval(
            request_validator.canonical_hash(gaps),
            state["business_request_hash"],
        )
        self.assertEqual(state_validator.validate_state(state)["status"], "PASS")

    def test_query_preview_must_bind_request(self) -> None:
        state = valid_delivered_state()
        state["query"]["preview"]["business_request_hash"] = digest("f")
        state["query"]["query_spec_hash"] = request_validator.canonical_hash(
            state["query"]["preview"]
        )
        state["query"]["human_approval"] = approval(
            state["query"]["query_spec_hash"],
            state["business_request_hash"],
        )
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_preview_cannot_omit_fields(self) -> None:
        state = valid_delivered_state()
        del state["query"]["preview"]["fields"]
        state["query"]["query_spec_hash"] = request_validator.canonical_hash(
            state["query"]["preview"]
        )
        state["query"]["human_approval"] = approval(
            state["query"]["query_spec_hash"],
            state["business_request_hash"],
        )
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_suspicious_identifier_field_blocks(self) -> None:
        state = valid_delivered_state()
        preview = state["query"]["preview"]
        preview["fields"].append("customer_id")
        state["query"]["accessed_fields"].append("customer_id")
        query_hash = request_validator.canonical_hash(preview)
        state["query"]["query_spec_hash"] = query_hash
        state["query"]["human_approval"] = approval(query_hash, state["business_request_hash"])
        manifest = state["safety"]["classification_manifest"]
        manifest["query_spec_hash"] = query_hash
        manifest["fields"].append(
            {
                "name": "customer_id",
                "uses": ["select"],
                "classification": "non_pii",
                "evidence": evidence("classification:customer-id", "customer_id"),
            }
        )
        state["safety"]["classification_manifest_hash"] = request_validator.canonical_hash(manifest)
        for section in ("execution", "validation"):
            state[section]["query_spec_hash"] = query_hash
        state["delivery"]["provenance"]["query_spec_hash"] = query_hash
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_open_question_count_must_reconcile(self) -> None:
        state = valid_delivered_state()
        state["open_questions"] = [
            {
                "id": "definition",
                "question": "Confirm the denominator",
                "blocking": True,
                "resolved": False,
            }
        ]
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_no_query_executed_stage_blocks(self) -> None:
        state = valid_no_query_state()
        state["stage"] = "executed"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_gap_approval_cannot_be_post_hoc(self) -> None:
        state = valid_delivered_state()
        gaps = [{"id": "freshness-note", "blocking": False}]
        state["sourcing"]["status"] = "READY_WITH_GAPS"
        state["sourcing"]["gaps"] = gaps
        receipt = approval(request_validator.canonical_hash(gaps), state["business_request_hash"])
        receipt["timestamp"] = "2099-01-01T00:00:00+00:00"
        state["sourcing"]["gap_approval"] = receipt
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_warning_approval_cannot_be_post_hoc(self) -> None:
        state = valid_delivered_state()
        state["validation"]["status"] = "WARNING_APPROVED"
        receipt = approval(
            state["validation"]["validation_report_hash"],
            state["business_request_hash"],
        )
        receipt["timestamp"] = "2099-01-01T00:00:00+00:00"
        state["validation"]["warning_approval"] = receipt
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_raw_value_aggregation_blocks(self) -> None:
        state = valid_delivered_state()
        state["query"]["preview"]["aggregations"][0]["function"] = "collect_list"
        rebind_query(state)
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_unsupported_filter_operator_blocks(self) -> None:
        state = valid_delivered_state()
        value_hash = digest("8")
        state["query"]["preview"]["filters"] = [
            {
                "field": "week",
                "operator": "totally_untyped",
                "value_hash": value_hash,
                "value_classification": "non_pii",
                "value_evidence": evidence("filter:week", value_hash),
            }
        ]
        manifest = state["safety"]["classification_manifest"]
        manifest["fields"][0]["uses"].append("filter")
        rebind_query(state)
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_post_approval_csv_limit_change_blocks(self) -> None:
        state = valid_delivered_state(output_mode="csv")
        state["execution"]["max_export_rows"] = 2000000000
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_blocked_state_cannot_retain_numbers(self) -> None:
        state = valid_no_query_state()
        state["stage"] = "blocked"
        state["facts"] = [{"metric": "conversion_rate", "value": 0.42}]
        state["delivery"] = {"status": "PARTIAL", "artifact_hash": digest("1")}
        state["execution"] = {"result_count": 1}
        state["failure"] = {
            "layer": "execution",
            "code": "QUERY_FAILED",
            "reason": "The approved query did not complete.",
            "next_human_action": "Inspect the execution failure.",
        }
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_blocked_state_requires_failure_contract(self) -> None:
        state = valid_no_query_state()
        state["stage"] = "blocked"
        state["delivery"] = {}
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_no_query_measurement_delivery_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_no_query_state())["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
