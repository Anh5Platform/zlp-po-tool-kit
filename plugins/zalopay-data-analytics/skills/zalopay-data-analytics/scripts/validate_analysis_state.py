#!/usr/bin/env python3
"""Validate approval, authorisation, execution, validation, and delivery state."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from validate_analysis_request import canonical_hash, validate_request


STAGES = {
    "framed",
    "sourced",
    "awaiting_confirmation",
    "approved",
    "executed",
    "validated",
    "delivered",
    "blocked",
}
QUERY_STAGES = {"approved", "executed", "validated", "delivered"}
HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
RESTRICTED = {"pii", "sensitive"}


def load_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("state must be a JSON object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_hash(value: Any) -> bool:
    return isinstance(value, str) and HASH_PATTERN.fullmatch(value) is not None


def parse_timestamp(value: Any) -> datetime | None:
    if not nonempty(value):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.utcoffset() is not None else None


def count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def receipt(
    value: Any,
    expected_query_hash: str,
    expected_request_hash: str,
    errors: list[str],
) -> None:
    if not isinstance(value, dict):
        errors.append("human query approval is required")
        return
    principal = value.get("principal")
    if (
        not isinstance(principal, dict)
        or principal.get("type") != "human"
        or not nonempty(principal.get("id"))
    ):
        errors.append("query approval principal must identify a human")
    if parse_timestamp(value.get("timestamp")) is None:
        errors.append("query approval timestamp must be timezone-aware")
    if value.get("approved_hash") != expected_query_hash:
        errors.append("query approval must bind the query hash")
    if value.get("business_request_hash") != expected_request_hash:
        errors.append("query approval must bind the business request")


def classifications(preview: dict[str, Any], errors: list[str]) -> tuple[set[str], set[str]]:
    classes: set[str] = set()
    names: set[str] = set()
    sources = preview.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("preview sources must be non-empty")
        return classes, names
    for source_index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"preview source {source_index} must be an object")
            continue
        fields = source.get("fields")
        if not isinstance(fields, list) or not fields:
            errors.append(f"preview source {source_index} needs fields")
            continue
        for field_index, field in enumerate(fields):
            if not isinstance(field, dict) or not nonempty(field.get("name")):
                errors.append(f"preview field {source_index}:{field_index} needs name")
                continue
            classification = field.get("classification")
            if classification not in {"non_pii", "pii", "sensitive"}:
                errors.append(f"preview field {field['name']} classification is invalid")
            elif not nonempty(field.get("classification_evidence")):
                errors.append(f"preview field {field['name']} needs classification evidence")
            else:
                classes.add(classification)
                names.add(field["name"])
    return classes, names


def validate_authorization(
    auth: Any,
    query_hash: str,
    purpose: str,
    field_names: set[str],
    required_actions: set[str],
    required_classes: set[str],
    execution_start: datetime | None,
    errors: list[str],
) -> None:
    if not isinstance(auth, dict):
        errors.append("restricted processing requires execution authorization receipt")
        return
    if auth.get("verification_status") != "VERIFIED":
        errors.append("authorization receipt must be verified")
    if auth.get("verified_by_runner") is not True:
        errors.append("authorization receipt must be verified by the execution runner")
    for field in ("receipt_id", "profile_name", "evidence_source"):
        if not nonempty(auth.get(field)):
            errors.append(f"authorization {field} is required")
    principal = auth.get("principal")
    if (
        not isinstance(principal, dict)
        or principal.get("type") != "human"
        or not nonempty(principal.get("id"))
    ):
        errors.append("authorization principal must identify the authenticated human runner")
    if auth.get("query_spec_hash") != query_hash:
        errors.append("authorization must bind the approved query hash")
    purposes = auth.get("allowed_purposes")
    if not isinstance(purposes, list) or purpose not in purposes:
        errors.append("authorization does not cover the query purpose")
    allowed_fields = auth.get("allowed_fields")
    if not isinstance(allowed_fields, list) or not field_names <= set(allowed_fields):
        errors.append("authorization does not cover every accessed field")
    allowed_classes = auth.get("allowed_classifications")
    if not isinstance(allowed_classes, list) or not required_classes <= set(allowed_classes):
        errors.append("authorization does not cover field classifications")
    actions = auth.get("allowed_actions")
    if not isinstance(actions, list) or not required_actions <= set(actions):
        errors.append("authorization does not cover required actions")
    issued = parse_timestamp(auth.get("issued_at"))
    expires = parse_timestamp(auth.get("expires_at"))
    if issued is None or expires is None or expires <= issued:
        errors.append("authorization timestamps are invalid")
    elif execution_start is not None and not (issued <= execution_start <= expires):
        errors.append("authorization was not valid at execution start")


def validate_preview_field_coverage(preview: dict[str, Any], errors: list[str]) -> None:
    declared: set[str] = set()
    for source in preview.get("sources", []):
        if not isinstance(source, dict):
            continue
        alias = source.get("alias")
        for field in source.get("fields", []):
            if not isinstance(field, dict) or not nonempty(field.get("name")):
                continue
            name = str(field["name"])
            declared.add(name)
            if nonempty(alias):
                declared.add(f"{alias}.{name}")

    references: list[tuple[str, Any]] = []
    for index, item in enumerate(preview.get("filters", [])):
        if isinstance(item, dict):
            references.append(
                (f"filters[{index}]", item.get("field", item.get("column")))
            )
    for index, item in enumerate(preview.get("joins", [])):
        if isinstance(item, dict):
            references.append((f"joins[{index}].left_field", item.get("left_field")))
            references.append((f"joins[{index}].right_field", item.get("right_field")))
    for index, field in enumerate(preview.get("group_by", [])):
        references.append((f"group_by[{index}]", field))
    derived: set[str] = set()
    for index, item in enumerate(preview.get("aggregations", [])):
        if not isinstance(item, dict):
            continue
        field = item.get("field", item.get("column"))
        if field not in (None, "*"):
            references.append((f"aggregations[{index}]", field))
        output = item.get("output", item.get("alias"))
        if nonempty(output):
            derived.add(str(output))
    for path, reference in references:
        if not nonempty(reference) or str(reference) not in declared:
            errors.append(f"{path} must reference a classified preview field")
    for index, field in enumerate(preview.get("output_fields", [])):
        if not nonempty(field) or str(field) not in declared | derived:
            errors.append(f"output_fields[{index}] must be classified or derived")


def validate_warning_approval(
    validation: dict[str, Any],
    delivery_time: datetime | None,
    errors: list[str],
) -> None:
    approval = validation.get("warning_approval")
    if not isinstance(approval, dict):
        errors.append("WARNING_APPROVED requires warning_approval")
        return
    principal = approval.get("principal")
    if (
        not isinstance(principal, dict)
        or principal.get("type") != "human"
        or not nonempty(principal.get("id"))
    ):
        errors.append("warning approval principal must identify a human")
    approved_at = parse_timestamp(approval.get("timestamp"))
    if approved_at is None:
        errors.append("warning approval timestamp must be timezone-aware")
    elif delivery_time is not None and approved_at > delivery_time:
        errors.append("warning approval must precede delivery")


def validate_state(state: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if state.get("version") != 2:
        errors.append("version must be 2")
    stage = state.get("stage")
    if stage not in STAGES:
        errors.append(f"stage must be one of {sorted(STAGES)}")

    request = state.get("request")
    if not isinstance(request, dict):
        errors.append("request artifact must be embedded")
        request = {}
    request_report = validate_request(request)
    if request_report["status"] != "PASS":
        errors.append("embedded request does not pass validation")
    request_hash = request_report["business_request_hash"]
    if state.get("business_request_hash") != request_hash:
        errors.append("business request hash mismatch")
    if state.get("request_id") != request.get("request_id"):
        errors.append("state request_id must match request")

    for key in ("facts", "assumptions", "hypotheses", "open_questions"):
        if not isinstance(state.get(key), list):
            errors.append(f"{key} must be a list")

    safety = state.get("safety")
    if not isinstance(safety, dict):
        errors.append("safety must be an object")
        safety = {}
    if safety.get("secrets_detected") is not False:
        errors.append("secrets_detected must be explicitly false")

    data_required = request.get("data_required") is True
    if not data_required and stage not in {"framed", "validated", "delivered", "blocked"}:
        errors.append("no-query route has an invalid stage")

    reasoning = state.get("reasoning")
    if not isinstance(reasoning, dict):
        errors.append("reasoning must be an object")
        reasoning = {}
    if reasoning.get("validator_status") != "PASS":
        errors.append("data-processing-helper contract must pass validation")
    if not valid_hash(reasoning.get("contract_hash")):
        errors.append("reasoning contract hash is required")

    sourcing = state.get("sourcing")
    if not isinstance(sourcing, dict):
        sourcing = {}
    query = state.get("query")
    if not isinstance(query, dict):
        query = {}
    execution = state.get("execution")
    if not isinstance(execution, dict):
        execution = {}
    validation = state.get("validation")
    if not isinstance(validation, dict):
        validation = {}
    delivery = state.get("delivery")
    if not isinstance(delivery, dict):
        delivery = {}

    query_hash = ""
    preview: dict[str, Any] = {}
    classes: set[str] = set()
    field_names: set[str] = set()
    if data_required and stage in QUERY_STAGES:
        if sourcing.get("status") not in {"READY", "READY_WITH_GAPS"}:
            errors.append("sourcing must be READY or READY_WITH_GAPS")
        if query.get("explorer_handoff_status") != "PASS":
            errors.append("datahub-explorer handoff must pass")
        preview_wrapper = query.get("preview")
        if not isinstance(preview_wrapper, dict):
            errors.append("canonical query preview is required")
            preview_wrapper = {}
        preview = preview_wrapper.get("spec")
        if not isinstance(preview, dict):
            errors.append("query preview spec is required")
            preview = {}
        query_hash = canonical_hash(preview)
        if preview_wrapper.get("query_spec_hash") != query_hash:
            errors.append("query preview hash mismatch")
        if query.get("query_spec_hash") != query_hash:
            errors.append("query state hash mismatch")
        if preview.get("business_request_hash") != request_hash:
            errors.append("query preview must bind the business request")
        if preview.get("delivery_mode") != request.get("delivery_request", {}).get("mode"):
            errors.append("query preview delivery mode must match request")
        receipt(query.get("human_approval"), query_hash, request_hash, errors)
        classes, field_names = classifications(preview, errors)
        validate_preview_field_coverage(preview, errors)
        handling = preview.get("data_handling")
        if not isinstance(handling, dict):
            errors.append("preview data_handling is required")
            handling = {}
        restricted = bool(classes & RESTRICTED)
        if handling.get("contains_restricted_data") is not restricted:
            errors.append("preview restricted-data flag does not match classifications")
        is_sample = preview.get("request_type") == "bounded_sample"
        if is_sample:
            sample = preview.get("sample")
            if (
                not isinstance(sample, dict)
                or not isinstance(sample.get("max_rows"), int)
                or isinstance(sample.get("max_rows"), bool)
                or not 1 <= sample["max_rows"] <= 100
                or sample.get("local_only") is not True
            ):
                errors.append("bounded sample policy is invalid")

        start = parse_timestamp(execution.get("started_at"))
        required_actions = {"query"}
        if is_sample:
            required_actions.add("sample")
        if request.get("local_materialization_requested") is True:
            required_actions.add("local_materialization")
        if restricted or is_sample or "local_materialization" in required_actions:
            validate_authorization(
                safety.get("authorization_receipt"),
                query_hash,
                str(preview.get("purpose", "")),
                field_names,
                required_actions,
                classes,
                start,
                errors,
            )

    result_hash = ""
    if data_required and stage in {"executed", "validated", "delivered"}:
        if execution.get("status") != "COMPLETE":
            errors.append("execution status must be COMPLETE")
        if execution.get("query_spec_hash") != query_hash:
            errors.append("execution must bind the query hash")
        if execution.get("is_truncated") is not False:
            errors.append("execution must be explicitly untruncated")
        for key in ("source_match_count", "result_count", "estimated_output_bytes"):
            if not count(execution.get(key)):
                errors.append(f"execution {key} must be a non-negative integer")
        if not nonempty(execution.get("run_id")):
            errors.append("execution run_id is required")
        started = parse_timestamp(execution.get("started_at"))
        finished = parse_timestamp(execution.get("finished_at"))
        if started is None or finished is None or finished < started:
            errors.append("execution timestamps are invalid")
        approval_time = parse_timestamp(query.get("human_approval", {}).get("timestamp"))
        if started is not None and approval_time is not None and started < approval_time:
            errors.append("execution cannot start before approval")
        result_hash = execution.get("result_artifact_hash")
        if not valid_hash(result_hash):
            errors.append("execution result_artifact_hash is required")
        limits = preview.get("limits", {})
        if execution.get("max_result_rows") != limits.get("max_result_rows"):
            errors.append("execution row limit must match preview")
        if execution.get("max_result_bytes") != limits.get("max_result_bytes"):
            errors.append("execution byte limit must match preview")

    validation_hash = ""
    if stage in {"validated", "delivered"}:
        if validation.get("status") not in {"PASS", "WARNING_APPROVED"}:
            errors.append("validation must PASS or be WARNING_APPROVED")
        if validation.get("business_request_hash") != request_hash:
            errors.append("validation must bind the request")
        if data_required:
            if validation.get("query_spec_hash") != query_hash:
                errors.append("validation must bind the query")
            if validation.get("result_artifact_hash") != result_hash:
                errors.append("validation must bind the result")
        validation_hash = validation.get("validation_report_hash")
        if not valid_hash(validation_hash):
            errors.append("validation_report_hash is required")
        if validation.get("status") == "WARNING_APPROVED":
            validate_warning_approval(
                validation,
                parse_timestamp(delivery.get("delivered_at")) if stage == "delivered" else None,
                errors,
            )

    if stage == "delivered":
        mode = request.get("delivery_request", {}).get("mode")
        if delivery.get("status") != "COMPLETE" or delivery.get("mode") != mode:
            errors.append("delivery status and mode must match the request")
        delivered_at = parse_timestamp(delivery.get("delivered_at"))
        if delivered_at is None:
            errors.append("delivery timestamp must be timezone-aware")
        execution_finished = parse_timestamp(execution.get("finished_at"))
        if (
            data_required
            and delivered_at is not None
            and execution_finished is not None
            and delivered_at < execution_finished
        ):
            errors.append("delivery cannot precede execution completion")
        if not valid_hash(delivery.get("artifact_hash")):
            errors.append("delivery artifact_hash is required")
        if delivery.get("validation_report_hash") != validation_hash:
            errors.append("delivery must bind validation")
        if mode in {"csv", "html"} and request.get("delivery_request", {}).get("explicit") is not True:
            errors.append(f"{mode} requires explicit user request")
        if mode == "csv":
            limits = preview.get("limits", {})
            if (
                not count(execution.get("result_count"))
                or execution.get("result_count") > limits.get("max_result_rows", -1)
                or not count(execution.get("estimated_output_bytes"))
                or execution.get("estimated_output_bytes") > limits.get("max_result_bytes", -1)
            ):
                errors.append("complete CSV exceeds approved output limits")
            if delivery.get("complete_output") is not True:
                errors.append("CSV delivery must contain the complete output")
        if mode == "chat" and delivery.get("contains_raw_restricted_values") is not False:
            errors.append("chat must not contain raw restricted values")
        if mode in {"csv", "html"} and classes & RESTRICTED:
            if delivery.get("local_materialization_authorized") is not True:
                errors.append("restricted local artifact needs materialization authorization")

    if stage == "blocked":
        failure = state.get("failure")
        if not isinstance(failure, dict) or not all(
            nonempty(failure.get(key))
            for key in ("layer", "code", "reason", "next_human_action")
        ):
            errors.append("blocked state requires structured failure")
        if state.get("facts"):
            errors.append("blocked state cannot contain business facts")
        for section in ("execution", "validation", "delivery"):
            value = state.get(section)
            if isinstance(value, dict) and any(
                item not in (None, False, "", [], {}) for item in value.values()
            ):
                errors.append(f"blocked state cannot contain {section} claims")

    return {"status": "PASS" if not errors else "BLOCKED", "stage": stage, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state")
    args = parser.parse_args()
    try:
        report = validate_state(load_json(args.state))
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        report = {"status": "BLOCKED", "stage": None, "errors": [str(exc)]}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
