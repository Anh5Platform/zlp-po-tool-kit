#!/usr/bin/env python3
"""Validate artifact-bound state before execution or delivery."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from validate_analysis_request import (
    DATA_REQUIRED_MODES,
    MODES,
    canonical_hash,
    validate_request,
)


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
VALIDATION_STATUSES = {"PASS", "WARNING_APPROVED"}
HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
FIELD_USES = {"select", "filter", "join", "group", "sort", "calculate", "output"}
SUSPICIOUS_FIELD_TOKENS = {
    "email",
    "phone",
    "full_name",
    "customer_id",
    "user_id",
    "merchant_id",
    "account_id",
    "device_id",
}
FILTER_OPERATORS = {
    "eq",
    "neq",
    "in",
    "not_in",
    "gt",
    "gte",
    "lt",
    "lte",
    "between",
    "is_null",
    "is_not_null",
}
AGGREGATE_FUNCTIONS = {"count", "count_distinct", "sum", "avg", "min", "max"}


def load_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("state must be a JSON object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_hash(value: Any) -> bool:
    return isinstance(value, str) and HASH_PATTERN.fullmatch(value) is not None


def valid_timestamp(value: Any) -> bool:
    return parse_timestamp(value) is not None


def parse_timestamp(value: Any) -> datetime | None:
    if not nonempty(value):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.utcoffset() is not None else None


def valid_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def require_receipt(
    receipt: Any,
    expected_hash: str,
    expected_request_hash: str,
    label: str,
    errors: list[str],
) -> None:
    if not isinstance(receipt, dict):
        errors.append(f"{label} receipt is required")
        return
    principal = receipt.get("principal")
    if not isinstance(principal, dict):
        errors.append(f"{label} principal is required")
    elif principal.get("type") != "human" or not nonempty(principal.get("id")):
        errors.append(f"{label} principal must identify a human")
    if not valid_timestamp(receipt.get("timestamp")):
        errors.append(f"{label} timestamp must be timezone-aware RFC 3339")
    if receipt.get("approved_hash") != expected_hash:
        errors.append(f"{label} receipt must bind the approved hash")
    if receipt.get("business_request_hash") != expected_request_hash:
        errors.append(f"{label} receipt must bind the business request")
    if not nonempty(receipt.get("rationale")):
        errors.append(f"{label} rationale is required")


def dict_section(state: dict[str, Any], name: str, errors: list[str]) -> dict[str, Any]:
    value = state.get(name)
    if not isinstance(value, dict):
        errors.append(f"{name} must be an object")
        return {}
    return value


def validate_evidence(
    evidence: Any,
    expected_subject: str,
    label: str,
    errors: list[str],
) -> None:
    if not isinstance(evidence, dict):
        errors.append(f"{label} evidence receipt is required")
        return
    for field in ("evidence_id", "authority", "revision"):
        if not nonempty(evidence.get(field)):
            errors.append(f"{label} evidence needs {field}")
    if not valid_timestamp(evidence.get("observed_at")):
        errors.append(f"{label} evidence needs timezone-aware observed_at")
    if not valid_hash(evidence.get("content_hash")):
        errors.append(f"{label} evidence needs content_hash")
    if evidence.get("subject") != expected_subject:
        errors.append(f"{label} evidence must bind its subject")
    if evidence.get("classification") != "non_pii":
        errors.append(f"{label} evidence must assert approved non_pii")


def validate_preview(preview: dict[str, Any], errors: list[str]) -> dict[str, set[str]]:
    uses_by_field: dict[str, set[str]] = {}
    fields = preview.get("fields")
    if (
        not isinstance(fields, list)
        or not fields
        or not all(nonempty(field) for field in fields)
        or len(set(fields)) != len(fields)
    ):
        errors.append("preview.fields must be a non-empty unique string list")
        fields = []
    field_names = set(fields)
    for field in field_names:
        uses_by_field[field] = {"select"}

    if preview.get("aggregate_only") is not True:
        errors.append("query preview must be aggregate_only")
    if preview.get("request_type") not in {"bounded_analysis", "bounded_validation"}:
        errors.append("query preview request_type is invalid")
    partitions = preview.get("partitions")
    if (
        not isinstance(partitions, list)
        or not partitions
        or not all(nonempty(partition) for partition in partitions)
    ):
        errors.append("query preview requires explicit non-empty partitions")
    limits = preview.get("limits")
    if not isinstance(limits, dict):
        errors.append("query preview requires approved output limits")
    else:
        for field in ("max_export_rows", "max_export_bytes"):
            if not valid_count(limits.get(field)):
                errors.append(f"query preview limit {field} must be non-negative integer")

    filters = preview.get("filters")
    if not isinstance(filters, list):
        errors.append("preview.filters must be a list")
        filters = []
    for index, item in enumerate(filters):
        if not isinstance(item, dict) or item.get("field") not in field_names:
            errors.append(f"preview filter {index} has an invalid field")
            continue
        if item.get("operator") not in FILTER_OPERATORS:
            errors.append(f"preview filter {index} has an unsupported operator")
        if not valid_hash(item.get("value_hash")):
            errors.append(f"preview filter {index} needs a bound value_hash")
        if item.get("value_classification") != "non_pii":
            errors.append(f"preview filter {index} value must be approved non_pii")
        validate_evidence(
            item.get("value_evidence"),
            item.get("value_hash", ""),
            f"preview filter {index} value",
            errors,
        )
        uses_by_field[item["field"]].add("filter")

    joins = preview.get("joins")
    if not isinstance(joins, list):
        errors.append("preview.joins must be a list")
        joins = []
    for index, item in enumerate(joins):
        if not isinstance(item, dict):
            errors.append(f"preview join {index} must be an object")
            continue
        for side in ("left_field", "right_field"):
            field = item.get(side)
            if field not in field_names:
                errors.append(f"preview join {index} has invalid {side}")
            else:
                uses_by_field[field].add("join")
        if item.get("kind") not in {"inner", "left", "right", "full"}:
            errors.append(f"preview join {index} has invalid kind")

    groupings = preview.get("groupings")
    if not isinstance(groupings, list) or not all(field in field_names for field in groupings):
        errors.append("preview.groupings must contain only declared fields")
        groupings = []
    for field in groupings:
        uses_by_field[field].add("group")

    aggregations = preview.get("aggregations")
    if not isinstance(aggregations, list) or not aggregations:
        errors.append("preview.aggregations must be a non-empty list")
        aggregations = []
    aggregate_outputs: set[str] = set()
    for index, item in enumerate(aggregations):
        if not isinstance(item, dict):
            errors.append(f"preview aggregation {index} must be an object")
            continue
        source = item.get("field")
        output = item.get("output")
        if source not in field_names or output not in field_names:
            errors.append(f"preview aggregation {index} fields must be declared")
            continue
        if item.get("function") not in AGGREGATE_FUNCTIONS:
            errors.append(f"preview aggregation {index} function is not safely bounded")
        uses_by_field[source].add("calculate")
        uses_by_field[output].add("output")
        aggregate_outputs.add(output)

    sorts = preview.get("sorts")
    if not isinstance(sorts, list):
        errors.append("preview.sorts must be a list")
        sorts = []
    for index, item in enumerate(sorts):
        if (
            not isinstance(item, dict)
            or item.get("field") not in field_names
            or item.get("direction") not in {"asc", "desc"}
        ):
            errors.append(f"preview sort {index} is invalid")
            continue
        uses_by_field[item["field"]].add("sort")

    output_fields = preview.get("output_fields")
    if not isinstance(output_fields, list) or not all(
        field in field_names for field in output_fields
    ):
        errors.append("preview.output_fields must contain only declared fields")
        output_fields = []
    if set(output_fields) != set(groupings) | aggregate_outputs:
        errors.append("preview output must equal groupings plus aggregate outputs")
    for field in output_fields:
        uses_by_field[field].add("output")
    return uses_by_field


def validate_classification(
    safety: dict[str, Any],
    query: dict[str, Any],
    expected_hash: str,
    expected_request_hash: str,
    expected_uses: dict[str, set[str]],
    errors: list[str],
) -> None:
    manifest = safety.get("classification_manifest")
    if not isinstance(manifest, dict):
        errors.append("classification_manifest is required")
        return
    manifest_hash = safety.get("classification_manifest_hash")
    if manifest_hash != canonical_hash(manifest):
        errors.append("classification manifest hash mismatch")
    if manifest.get("query_spec_hash") != expected_hash:
        errors.append("classification manifest must bind the query hash")
    if manifest.get("business_request_hash") != expected_request_hash:
        errors.append("classification manifest must bind the business request")
    fields = manifest.get("fields")
    if not isinstance(fields, list) or not fields:
        errors.append("classification manifest must contain fields")
        return

    classified_names: set[str] = set()
    for index, field in enumerate(fields):
        if not isinstance(field, dict):
            errors.append(f"classification field {index} must be an object")
            continue
        name = field.get("name")
        uses = field.get("uses")
        if not nonempty(name):
            errors.append(f"classification field {index} needs a name")
        elif name in classified_names:
            errors.append(f"classification field {index} duplicates {name}")
        else:
            classified_names.add(name)
            normalized_name = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
            if any(token in normalized_name for token in SUSPICIOUS_FIELD_TOKENS):
                errors.append(f"classification field {index} has a suspicious identifier name")
        if field.get("classification") != "non_pii":
            errors.append(f"classification field {index} must be approved non_pii")
        validate_evidence(
            field.get("evidence"),
            name if nonempty(name) else "",
            f"classification field {index}",
            errors,
        )
        if not isinstance(uses, list) or not uses or not set(uses) <= FIELD_USES:
            errors.append(f"classification field {index} has invalid uses")
        elif nonempty(name) and set(uses) != expected_uses.get(name, set()):
            errors.append(f"classification field {index} uses do not match the query preview")

    accessed = query.get("accessed_fields")
    if not isinstance(accessed, list) or not accessed or not all(nonempty(item) for item in accessed):
        errors.append("query accessed_fields must be a non-empty string list")
    elif classified_names != set(accessed):
        errors.append("classification manifest must exactly cover accessed_fields")


def validate_state(state: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if state.get("version") != 1:
        errors.append("version must be 1")
    if not nonempty(state.get("request_id")):
        errors.append("request_id must be a non-empty string")
    stage = state.get("stage")
    if stage not in STAGES:
        errors.append(f"stage must be one of {sorted(STAGES)}")

    request = state.get("request")
    if not isinstance(request, dict):
        errors.append("request artifact must be embedded")
        request = {}
    request_report = validate_request(request)
    if request_report["status"] != "PASS":
        errors.append("embedded request does not pass request validation")
    request_hash = request_report["business_request_hash"]
    if state.get("business_request_hash") != request_hash:
        errors.append("business request hash mismatch")
    if state.get("request_id") != request.get("request_id"):
        errors.append("state request_id must match embedded request")

    mode = request.get("mode")
    data_required = request.get("data_required")
    scope = request.get("analysis_scope")
    if mode not in MODES:
        errors.append("embedded request mode is invalid")
    if mode in DATA_REQUIRED_MODES and data_required is not True:
        errors.append(f"{mode} cannot use a no-query route")
    if data_required is False and mode != "design_measurement":
        errors.append("only design_measurement may use a no-query route")
    if data_required is False and stage not in {"framed", "validated", "delivered", "blocked"}:
        errors.append("no-query measurement route has an invalid lifecycle stage")

    for field in ("facts", "assumptions", "hypotheses", "open_questions"):
        if not isinstance(state.get(field), list):
            errors.append(f"{field} must be a list")
    open_questions = state.get("open_questions")
    unresolved_blocking = 0
    if isinstance(open_questions, list):
        for index, question in enumerate(open_questions):
            if not isinstance(question, dict):
                errors.append(f"open_questions[{index}] must be an object")
                continue
            if not nonempty(question.get("id")) or not nonempty(question.get("question")):
                errors.append(f"open_questions[{index}] needs id and question")
            if not isinstance(question.get("blocking"), bool):
                errors.append(f"open_questions[{index}].blocking must be boolean")
            if not isinstance(question.get("resolved"), bool):
                errors.append(f"open_questions[{index}].resolved must be boolean")
            if question.get("blocking") is True and question.get("resolved") is False:
                unresolved_blocking += 1
    blocking_questions = state.get("blocking_open_questions")
    if not valid_count(blocking_questions):
        errors.append("blocking_open_questions must be a non-negative integer")
    elif blocking_questions != unresolved_blocking:
        errors.append("blocking_open_questions must match unresolved blocking question records")
    elif stage in QUERY_STAGES and blocking_questions:
        errors.append("query execution cannot proceed with blocking open questions")

    safety = dict_section(state, "safety", errors)
    sourcing = dict_section(state, "sourcing", errors)
    query = dict_section(state, "query", errors)
    execution = dict_section(state, "execution", errors)
    validation = dict_section(state, "validation", errors)
    delivery = dict_section(state, "delivery", errors)

    if safety.get("secrets_detected") is not False:
        errors.append("secrets_detected must be explicitly false")
    if safety.get("scope") != scope:
        errors.append("safety scope must match the validated request")

    if data_required and stage in {"sourced", "awaiting_confirmation"} | QUERY_STAGES:
        if sourcing.get("status") not in {"READY", "READY_WITH_GAPS"}:
            errors.append("sourcing status must be READY or READY_WITH_GAPS")
        pins = sourcing.get("dataset_pins")
        if not isinstance(pins, list) or not pins or not all(nonempty(pin) for pin in pins):
            errors.append("at least one governed dataset pin is required")
        gaps = sourcing.get("gaps")
        if not isinstance(gaps, list):
            errors.append("sourcing gaps must be a list")
            gaps = []
        if stage in QUERY_STAGES:
            if any(not isinstance(gap, dict) or gap.get("blocking") is not False for gap in gaps):
                errors.append("all execution-stage sourcing gaps must be typed non-blocking")

    query_hash = ""
    preview_uses: dict[str, set[str]] = {}
    if data_required and stage in QUERY_STAGES:
        preview = query.get("preview")
        if not isinstance(preview, dict):
            errors.append("canonical query preview is required")
            preview = {}
        query_hash = canonical_hash(preview)
        if query.get("query_spec_hash") != query_hash:
            errors.append("query_spec_hash must match the canonical preview")
        if preview.get("business_request_hash") != request_hash:
            errors.append("query preview must bind the business request")
        if preview.get("sources") != sourcing.get("dataset_pins"):
            errors.append("query preview sources must match governed dataset pins")
        if preview.get("delivery_mode") != request.get("output_mode"):
            errors.append("query preview delivery mode must match the validated request")
        preview_uses = validate_preview(preview, errors)
        accessed = query.get("accessed_fields")
        if set(preview.get("fields", [])) != set(
            accessed if isinstance(accessed, list) else []
        ):
            errors.append("query accessed_fields must exactly match canonical preview fields")
        require_receipt(
            query.get("human_approval"),
            query_hash,
            request_hash,
            "query approval",
            errors,
        )
        validate_classification(
            safety,
            query,
            query_hash,
            request_hash,
            preview_uses,
            errors,
        )

        gaps = sourcing.get("gaps") if isinstance(sourcing.get("gaps"), list) else []
        if gaps:
            gaps_hash = canonical_hash(gaps)
            require_receipt(
                sourcing.get("gap_approval"),
                gaps_hash,
                request_hash,
                "gap approval",
                errors,
            )

    result_hash = ""
    if data_required and stage in {"executed", "validated", "delivered"}:
        if execution.get("status") != "COMPLETE":
            errors.append("execution status must be COMPLETE")
        if execution.get("query_spec_hash") != query_hash:
            errors.append("execution must bind the query hash")
        if execution.get("is_truncated") is not False:
            errors.append("executed result must be explicitly complete and not truncated")
        if execution.get("pagination_complete") is not True:
            errors.append("execution must prove pagination or result exhaustion")
        for field in ("source_match_count", "result_count"):
            if not valid_count(execution.get(field)):
                errors.append(f"execution {field} must be a non-negative integer")
        if valid_count(execution.get("source_match_count")) and valid_count(
            execution.get("result_count")
        ):
            if execution["result_count"] > execution["source_match_count"]:
                errors.append("result_count cannot exceed source_match_count")
        if not nonempty(execution.get("run_id")):
            errors.append("execution run_id is required")
        if not valid_timestamp(execution.get("started_at")) or not valid_timestamp(
            execution.get("finished_at")
        ):
            errors.append("execution timestamps must be timezone-aware RFC 3339")
        else:
            started = parse_timestamp(execution.get("started_at"))
            finished = parse_timestamp(execution.get("finished_at"))
            if started is not None and finished is not None and finished < started:
                errors.append("execution finished_at cannot precede started_at")
            approval_time = parse_timestamp(
                query.get("human_approval", {}).get("timestamp")
                if isinstance(query.get("human_approval"), dict)
                else None
            )
            if approval_time is not None and started is not None and started < approval_time:
                errors.append("execution cannot start before query approval")
        if execution.get("source_pins") != sourcing.get("dataset_pins"):
            errors.append("execution source pins must match sourcing")
        result_hash = execution.get("result_artifact_hash")
        if not valid_hash(result_hash):
            errors.append("execution result_artifact_hash must be a SHA-256 digest")
        for field in ("estimated_output_bytes", "max_export_rows", "max_export_bytes"):
            if not valid_count(execution.get(field)):
                errors.append(f"execution {field} must be a non-negative integer")
        if execution.get("csv_eligible") not in {True, False}:
            errors.append("execution csv_eligible must be boolean")
        preview_limits = (
            query.get("preview", {}).get("limits")
            if isinstance(query.get("preview"), dict)
            else {}
        )
        if isinstance(preview_limits, dict):
            for field in ("max_export_rows", "max_export_bytes"):
                if execution.get(field) != preview_limits.get(field):
                    errors.append(f"execution {field} must match the approved query preview")

    validation_hash = ""
    if stage in {"validated", "delivered"}:
        status = validation.get("status")
        if status not in VALIDATION_STATUSES:
            errors.append("validation must be PASS or WARNING_APPROVED")
        if validation.get("business_request_hash") != request_hash:
            errors.append("validation must bind the business request")
        if data_required:
            if validation.get("query_spec_hash") != query_hash:
                errors.append("validation must bind the query hash")
            if validation.get("result_artifact_hash") != result_hash:
                errors.append("validation must bind the result artifact")
        validation_hash = validation.get("validation_report_hash")
        if not valid_hash(validation_hash):
            errors.append("validation_report_hash must be a SHA-256 digest")
        if status == "WARNING_APPROVED":
            require_receipt(
                validation.get("warning_approval"),
                validation_hash,
                request_hash,
                "warning approval",
                errors,
            )

    if stage == "delivered":
        if delivery.get("status") != "COMPLETE":
            errors.append("delivery status must be COMPLETE")
        if delivery.get("mode") != request.get("output_mode"):
            errors.append("delivery mode must match the validated request")
        if not valid_timestamp(delivery.get("delivered_at")):
            errors.append("delivery timestamp must be timezone-aware RFC 3339")
        elif data_required:
            delivered_at = parse_timestamp(delivery.get("delivered_at"))
            finished_at = parse_timestamp(execution.get("finished_at"))
            if (
                delivered_at is not None
                and finished_at is not None
                and delivered_at < finished_at
            ):
                errors.append("delivery cannot precede execution completion")
        if not valid_hash(delivery.get("artifact_hash")):
            errors.append("delivery artifact_hash must be a SHA-256 digest")
        if delivery.get("validation_report_hash") != validation_hash:
            errors.append("delivery must bind the validation report")
        if delivery.get("mode") == "csv":
            if execution.get("csv_eligible") is not True:
                errors.append("CSV delivery requires authoritative csv_eligible=true")
            if validation.get("csv_eligible") is not True:
                errors.append("CSV delivery requires validation csv_eligible=true")
            if valid_count(execution.get("result_count")) and valid_count(
                execution.get("max_export_rows")
            ):
                if execution["result_count"] > execution["max_export_rows"]:
                    errors.append("CSV row count exceeds the approved limit")
            if valid_count(execution.get("estimated_output_bytes")) and valid_count(
                execution.get("max_export_bytes")
            ):
                if execution["estimated_output_bytes"] > execution["max_export_bytes"]:
                    errors.append("CSV byte estimate exceeds the approved limit")
        provenance = delivery.get("provenance")
        if not isinstance(provenance, dict):
            errors.append("structured delivery provenance is required")
            provenance = {}
        if data_required:
            if provenance.get("source_pins") != sourcing.get("dataset_pins"):
                errors.append("delivery provenance source pins must match sourcing")
            if provenance.get("query_spec_hash") != query_hash:
                errors.append("delivery provenance must bind the query hash")
            if provenance.get("result_artifact_hash") != result_hash:
                errors.append("delivery provenance must bind the result artifact")
        if provenance.get("business_request_hash") != request_hash:
            errors.append("delivery provenance must bind the business request")
        if provenance.get("validation_report_hash") != validation_hash:
            errors.append("delivery provenance must bind the validation report")

        delivered_at = parse_timestamp(delivery.get("delivered_at"))
        if isinstance(validation.get("warning_approval"), dict):
            warning_time = parse_timestamp(validation["warning_approval"].get("timestamp"))
            if (
                warning_time is not None
                and delivered_at is not None
                and warning_time > delivered_at
            ):
                errors.append("warning approval cannot occur after delivery")

    if data_required and stage in {"executed", "validated", "delivered"}:
        gap_receipt = sourcing.get("gap_approval")
        if isinstance(gap_receipt, dict):
            gap_time = parse_timestamp(gap_receipt.get("timestamp"))
            started_at = parse_timestamp(execution.get("started_at"))
            if gap_time is not None and started_at is not None and gap_time > started_at:
                errors.append("gap approval cannot occur after execution starts")

    if stage == "blocked":
        failure = state.get("failure")
        if not isinstance(failure, dict):
            errors.append("blocked state requires structured failure")
        else:
            for field in ("layer", "code", "reason", "next_human_action"):
                if not nonempty(failure.get(field)):
                    errors.append(f"blocked failure needs {field}")
        if state.get("facts"):
            errors.append("blocked state cannot contain business facts or numbers")
        forbidden_execution = {
            "result_count",
            "source_match_count",
            "result_artifact_hash",
            "estimated_output_bytes",
            "csv_eligible",
        }
        if forbidden_execution & set(execution):
            errors.append("blocked state cannot retain result or delivery metadata")
        if delivery.get("status") in {"COMPLETE", "PARTIAL"} or delivery.get("artifact_hash"):
            errors.append("blocked state cannot claim completed execution or delivery")

    status = "PASS" if not errors else "BLOCKED"
    return {"status": status, "stage": stage, "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state")
    args = parser.parse_args()
    try:
        report = validate_state(load_json(args.state))
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        report = {"status": "BLOCKED", "stage": None, "errors": [str(exc)], "warnings": []}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
