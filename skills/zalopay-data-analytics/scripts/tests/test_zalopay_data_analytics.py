"""Offline tests for zalopay-data-analytics orchestration gates."""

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


def digest(char: str) -> str:
    return "sha256:" + char * 64


def valid_request(mode: str = "diagnose_metric", data_required: bool = True) -> dict:
    return {
        "version": 2,
        "request_id": "req-001",
        "mode": mode,
        "decision": "Choose the first conversion driver to investigate.",
        "audience": "Product lead",
        "business_question": "Why did weekly conversion change?",
        "analysis_scope": "population",
        "grain": "weekly cohort",
        "timezone": "Asia/Ho_Chi_Minh",
        "time_range": {"start": "2026-07-01", "end": "2026-07-31"},
        "metric_definitions": [
            {
                "name": "conversion_rate",
                "formula": "successful / eligible",
                "grain": "weekly cohort",
            }
        ],
        "blocking_open_questions": [],
        "data_required": data_required,
        "delivery_request": {"mode": "chat", "explicit": False},
        "local_materialization_requested": False,
        "sample_request": None,
        "surface_scope": None,
    }


def preview_spec(request: dict, classification: str = "non_pii") -> dict:
    return {
        "spec_version": 2,
        "business_request_hash": request_validator.canonical_hash(request),
        "business_question": request["business_question"],
        "decision_supported": request["decision"],
        "request_type": "bounded_analysis",
        "grain": request["grain"],
        "timezone": request["timezone"],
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
                "fields": [
                    {
                        "name": "event_date",
                        "classification": "non_pii",
                        "classification_evidence": "evidence:event-date",
                    },
                    {
                        "name": "success",
                        "classification": classification,
                        "classification_evidence": "evidence:success",
                    },
                ],
            }
        ],
        "partition_scope": ["2026-07"],
        "operations": ["grouped_aggregate"],
        "filters": [],
        "joins": [],
        "group_by": ["event_date"],
        "aggregations": [{"function": "sum", "field": "success", "output": "total"}],
        "output_fields": ["event_date", "total"],
        "delivery_mode": request["delivery_request"]["mode"],
        "sample": None,
        "data_handling": {
            "contains_restricted_data": classification in {"pii", "sensitive"},
            "authorization_required": classification in {"pii", "sensitive"},
            "local_materialization_requested": request["local_materialization_requested"],
            "raw_values_in_chat": False,
        },
        "limits": {"max_result_rows": 1000, "max_result_bytes": 1000000},
    }


def approval(query_hash: str, request_hash: str) -> dict:
    return {
        "principal": {"type": "human", "id": "reviewer-001"},
        "timestamp": "2026-07-31T10:00:00+07:00",
        "approved_hash": query_hash,
        "business_request_hash": request_hash,
    }


def authorization(query_hash: str, fields: list[str], classes: list[str]) -> dict:
    return {
        "receipt_id": "auth-001",
        "verification_status": "VERIFIED",
        "verified_by_runner": True,
        "principal": {"type": "human", "id": "runner-001"},
        "profile_name": "jupyter-zalopay",
        "evidence_source": "jupyter-access-control",
        "query_spec_hash": query_hash,
        "allowed_purposes": ["product performance analysis"],
        "allowed_fields": fields,
        "allowed_classifications": classes,
        "allowed_actions": ["query", "sample", "local_materialization"],
        "issued_at": "2026-07-31T09:00:00+07:00",
        "expires_at": "2026-07-31T18:00:00+07:00",
    }


def valid_state(
    *,
    classification: str = "non_pii",
    mode: str = "chat",
    sample: bool = False,
) -> dict:
    request = valid_request()
    if mode in {"csv", "html"}:
        request["delivery_request"] = {"mode": mode, "explicit": True}
        request["local_materialization_requested"] = True
    if sample:
        request["sample_request"] = {
            "needed": True,
            "reason": "Validate event semantics.",
            "max_rows": 20,
        }
    request_hash = request_validator.canonical_hash(request)
    spec = preview_spec(request, classification)
    if sample:
        spec["request_type"] = "bounded_sample"
        spec["operations"] = ["sample"]
        spec["sample"] = {
            "max_rows": 20,
            "reason": "Validate event semantics.",
            "local_only": True,
        }
    query_hash = request_validator.canonical_hash(spec)
    fields = ["event_date", "success"]
    classes = ["non_pii"] if classification == "non_pii" else ["non_pii", classification]
    needs_auth = classification != "non_pii" or sample or mode in {"csv", "html"}
    result_hash = digest("b")
    validation_hash = digest("c")
    return {
        "version": 2,
        "request_id": request["request_id"],
        "request": request,
        "business_request_hash": request_hash,
        "stage": "delivered",
        "facts": [],
        "assumptions": [],
        "hypotheses": [],
        "open_questions": [],
        "reasoning": {
            "validator_status": "PASS",
            "contract_hash": digest("a"),
        },
        "safety": {
            "secrets_detected": False,
            "authorization_receipt": authorization(query_hash, fields, classes)
            if needs_auth
            else None,
        },
        "sourcing": {"status": "READY"},
        "query": {
            "explorer_handoff_status": "PASS",
            "preview": {
                "preview_version": 2,
                "query_spec_hash": query_hash,
                "spec": spec,
            },
            "query_spec_hash": query_hash,
            "human_approval": approval(query_hash, request_hash),
        },
        "execution": {
            "status": "COMPLETE",
            "query_spec_hash": query_hash,
            "run_id": "run-001",
            "source_match_count": 100,
            "result_count": 4,
            "estimated_output_bytes": 2048,
            "max_result_rows": 1000,
            "max_result_bytes": 1000000,
            "is_truncated": False,
            "started_at": "2026-07-31T10:01:00+07:00",
            "finished_at": "2026-07-31T10:02:00+07:00",
            "result_artifact_hash": result_hash,
        },
        "validation": {
            "status": "PASS",
            "business_request_hash": request_hash,
            "query_spec_hash": query_hash,
            "result_artifact_hash": result_hash,
            "validation_report_hash": validation_hash,
        },
        "delivery": {
            "status": "COMPLETE",
            "mode": mode,
            "delivered_at": "2026-07-31T10:03:00+07:00",
            "artifact_hash": digest("d"),
            "validation_report_hash": validation_hash,
            "complete_output": True,
            "contains_raw_restricted_values": False,
            "local_materialization_authorized": needs_auth,
        },
    }


class RequestTests(unittest.TestCase):
    def test_chat_is_default(self) -> None:
        self.assertEqual(request_validator.validate_request(valid_request())["status"], "PASS")

    def test_csv_requires_explicit_request(self) -> None:
        request = valid_request()
        request["delivery_request"] = {"mode": "csv", "explicit": False}
        request["local_materialization_requested"] = True
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")

    def test_html_requires_local_materialization(self) -> None:
        request = valid_request()
        request["delivery_request"] = {"mode": "html", "explicit": True}
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")

    def test_surface_scope_is_optional(self) -> None:
        request = valid_request()
        request["surface_scope"] = ["merchant-app"]
        self.assertEqual(request_validator.validate_request(request)["status"], "PASS")

    def test_sample_is_allowed_and_bounded(self) -> None:
        request = valid_request()
        request["sample_request"] = {"needed": True, "reason": "Validate semantics.", "max_rows": 20}
        self.assertEqual(request_validator.validate_request(request)["status"], "PASS")

    def test_sample_above_limit_blocks(self) -> None:
        request = valid_request()
        request["sample_request"] = {"needed": True, "reason": "Inspect.", "max_rows": 101}
        self.assertEqual(request_validator.validate_request(request)["status"], "BLOCKED")


class StateTests(unittest.TestCase):
    def test_aggregate_chat_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_state())["status"], "PASS")

    def test_authorized_pii_query_passes(self) -> None:
        self.assertEqual(
            state_validator.validate_state(valid_state(classification="pii"))["status"],
            "PASS",
        )

    def test_pii_without_receipt_blocks(self) -> None:
        state = valid_state(classification="pii")
        state["safety"]["authorization_receipt"] = None
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_authorized_bounded_sample_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_state(sample=True))["status"], "PASS")

    def test_sample_without_sample_permission_blocks(self) -> None:
        state = valid_state(sample=True)
        state["safety"]["authorization_receipt"]["allowed_actions"].remove("sample")
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_csv_complete_and_authorized_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_state(mode="csv"))["status"], "PASS")

    def test_oversized_csv_blocks(self) -> None:
        state = valid_state(mode="csv")
        state["execution"]["result_count"] = 1001
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_partial_csv_blocks(self) -> None:
        state = valid_state(mode="csv")
        state["delivery"]["complete_output"] = False
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_html_on_request_passes(self) -> None:
        self.assertEqual(state_validator.validate_state(valid_state(mode="html"))["status"], "PASS")

    def test_raw_pii_in_chat_blocks(self) -> None:
        state = valid_state(classification="pii")
        state["delivery"]["contains_raw_restricted_values"] = True
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_query_change_invalidates_approval(self) -> None:
        state = valid_state()
        state["query"]["preview"]["spec"]["partition_scope"] = ["2026-06"]
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_expired_authorization_blocks(self) -> None:
        state = valid_state(classification="pii")
        state["safety"]["authorization_receipt"]["expires_at"] = "2026-07-31T09:30:00+07:00"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_self_asserted_authorization_blocks(self) -> None:
        state = valid_state(classification="pii")
        state["safety"]["authorization_receipt"]["verification_status"] = "UNVERIFIED"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_warning_approval_cannot_be_post_hoc(self) -> None:
        state = valid_state()
        state["validation"]["status"] = "WARNING_APPROVED"
        state["validation"]["warning_approval"] = {
            "principal": {"type": "human", "id": "reviewer-001"},
            "timestamp": "2026-07-31T10:04:00+07:00",
        }
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_delivery_cannot_precede_execution(self) -> None:
        state = valid_state()
        state["delivery"]["delivered_at"] = "2026-07-31T10:01:30+07:00"
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_unclassified_filter_field_blocks(self) -> None:
        state = valid_state()
        state["query"]["preview"]["spec"]["filters"] = [
            {"field": "user_email", "operator": "eq", "value": "example"}
        ]
        spec = state["query"]["preview"]["spec"]
        query_hash = request_validator.canonical_hash(spec)
        state["query"]["preview"]["query_spec_hash"] = query_hash
        state["query"]["query_spec_hash"] = query_hash
        state["query"]["human_approval"]["approved_hash"] = query_hash
        state["execution"]["query_spec_hash"] = query_hash
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")

    def test_blocked_state_cannot_retain_delivery_claims(self) -> None:
        state = valid_state()
        state["stage"] = "blocked"
        state["failure"] = {
            "layer": "execution",
            "code": "QUERY_FAILED",
            "reason": "The approved query did not complete.",
            "next_human_action": "Review the failed run.",
        }
        self.assertEqual(state_validator.validate_state(state)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
