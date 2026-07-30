#!/usr/bin/env python3
"""Validate a governed DataHub-to-Jupyter handoff before execution."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ALLOWED_CHECKS = {
    "value_domain",
    "join_coverage",
    "join_cardinality",
    "null_behavior",
    "duplicate_behavior",
}
JOIN_CHECKS = {"join_coverage", "join_cardinality"}
HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
NON_HUMAN_APPROVER_PATTERN = re.compile(r"^(?:ai|agent|assistant|bot|model)(?:$|[-_: ])", re.I)
PROHIBITED_KEYS = {
    "access_token",
    "api_key",
    "cookie",
    "credential",
    "credentials",
    "password",
    "play_session",
    "refresh_token",
    "row_sample",
    "sample_rows",
    "secret",
    "token",
}


def finding(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def as_object(value: Any, label: str, findings: list[dict[str, str]]) -> dict[str, Any]:
    if not isinstance(value, dict):
        findings.append(finding("BLOCKED", "OBJECT_REQUIRED", f"{label} must be an object"))
        return {}
    return value


def string_value(
    value: Any, label: str, findings: list[dict[str, str]], *, blocked: bool = False
) -> str:
    if not isinstance(value, str) or not value.strip():
        severity = "BLOCKED" if blocked else "ERROR"
        findings.append(finding(severity, "VALUE_REQUIRED", f"{label} is required"))
        return ""
    return value.strip()


def string_list(value: Any, label: str, findings: list[dict[str, str]]) -> list[str]:
    if not isinstance(value, list) or not value:
        findings.append(finding("BLOCKED", "LIST_REQUIRED", f"{label} must be a non-empty list"))
        return []
    rendered: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            findings.append(
                finding("ERROR", "LIST_VALUE_INVALID", f"{label}[{index}] must be a non-empty string")
            )
        else:
            rendered.append(item.strip())
    if len(rendered) != len(set(rendered)):
        findings.append(finding("ERROR", "LIST_VALUE_DUPLICATE", f"{label} contains duplicates"))
    return rendered


def normalise_field(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def walk_prohibited_keys(value: Any, path: str = "$") -> list[str]:
    matches: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            key_text = str(key).strip().lower()
            child_path = f"{path}.{key}"
            if key_text in PROHIBITED_KEYS:
                matches.append(child_path)
            matches.extend(walk_prohibited_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            matches.extend(walk_prohibited_keys(child, f"{path}[{index}]"))
    return matches


def valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    candidate = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def compare_value(
    left: Any,
    right: Any,
    label: str,
    findings: list[dict[str, str]],
) -> None:
    if left != right:
        findings.append(finding("BLOCKED", "CONTEXT_MISMATCH", f"{label} does not match"))


def validate_handoff(envelope: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    prohibited = walk_prohibited_keys(envelope)
    if prohibited:
        findings.append(
            finding(
                "BLOCKED",
                "PROHIBITED_CONTENT",
                "handoff contains prohibited secret or row-sample keys: " + ", ".join(prohibited),
            )
        )

    if envelope.get("handoff_version") != 1:
        findings.append(finding("ERROR", "VERSION_INVALID", "handoff_version must be 1"))
    if envelope.get("source_skill") != "build-datahub-catalog":
        findings.append(
            finding("ERROR", "SOURCE_SKILL_INVALID", "source_skill must be build-datahub-catalog")
        )
    if envelope.get("executor_skill") != "jupyter-skill":
        findings.append(
            finding("ERROR", "EXECUTOR_SKILL_INVALID", "executor_skill must be jupyter-skill")
        )

    catalog = as_object(envelope.get("catalog_plan"), "catalog_plan", findings)
    approval = as_object(envelope.get("approval"), "approval", findings)
    request = as_object(envelope.get("validation_request"), "validation_request", findings)
    query = as_object(envelope.get("query_plan"), "query_plan", findings)
    bridge = as_object(query.get("catalog_handoff"), "query_plan.catalog_handoff", findings)

    decision = str(catalog.get("decision", "")).strip()
    if decision not in {"READY", "READY_WITH_GAPS"}:
        findings.append(
            finding(
                "BLOCKED",
                "CATALOG_NOT_EXECUTABLE",
                "catalog_plan.decision must be READY or READY_WITH_GAPS",
            )
        )
    if decision == "READY_WITH_GAPS" and catalog.get("execution_mode") != "validation_only":
        findings.append(
            finding(
                "BLOCKED",
                "EXECUTION_MODE_INVALID",
                "READY_WITH_GAPS requires execution_mode validation_only",
            )
        )

    if approval.get("approved") is not True:
        findings.append(
            finding("BLOCKED", "APPROVAL_REQUIRED", "explicit human execution approval is required")
        )
    approved_by = string_value(
        approval.get("approved_by"), "approval.approved_by", findings, blocked=True
    )
    if approved_by and NON_HUMAN_APPROVER_PATTERN.search(approved_by):
        findings.append(
            finding(
                "BLOCKED",
                "HUMAN_APPROVER_REQUIRED",
                "approval.approved_by must identify a human reviewer",
            )
        )
    if not valid_timestamp(approval.get("approved_at")):
        findings.append(
            finding(
                "BLOCKED",
                "APPROVAL_TIME_INVALID",
                "approval.approved_at must be a timezone-aware RFC3339 timestamp",
            )
        )

    if request.get("request_type") != "bounded_query":
        findings.append(
            finding(
                "BLOCKED",
                "REQUEST_TYPE_INVALID",
                "validation_request.request_type must be bounded_query",
            )
        )
    checks = string_list(request.get("checks"), "validation_request.checks", findings)
    unsupported = sorted(set(checks) - ALLOWED_CHECKS)
    if unsupported:
        findings.append(
            finding(
                "BLOCKED",
                "CHECK_NOT_ALLOWED",
                "unsupported validation checks: " + ", ".join(unsupported),
            )
        )
    if request.get("aggregate_only") is not True:
        findings.append(
            finding("BLOCKED", "AGGREGATE_ONLY_REQUIRED", "aggregate_only must be true")
        )
    if request.get("row_samples") is not False:
        findings.append(finding("BLOCKED", "ROW_SAMPLES_FORBIDDEN", "row_samples must be false"))

    partitions = request.get("partition_scope")
    if not isinstance(partitions, list) or not partitions:
        findings.append(
            finding(
                "BLOCKED",
                "PARTITION_SCOPE_REQUIRED",
                "validation_request.partition_scope must be explicit and non-empty",
            )
        )

    query_hash = string_value(
        request.get("query_spec_hash"),
        "validation_request.query_spec_hash",
        findings,
        blocked=True,
    )
    if query_hash and not HASH_PATTERN.fullmatch(query_hash):
        findings.append(
            finding(
                "BLOCKED",
                "QUERY_HASH_INVALID",
                "query_spec_hash must use sha256 followed by 64 lowercase hexadecimal characters",
            )
        )

    executor = string_value(
        request.get("authorised_executor"),
        "validation_request.authorised_executor",
        findings,
        blocked=True,
    )
    privacy_controls = request.get("privacy_controls")
    if not isinstance(privacy_controls, list) or not privacy_controls:
        findings.append(
            finding(
                "BLOCKED",
                "PRIVACY_CONTROLS_REQUIRED",
                "validation_request.privacy_controls must be non-empty",
            )
        )

    sources_value = request.get("sources")
    sources: list[dict[str, Any]] = []
    if not isinstance(sources_value, list) or not sources_value:
        findings.append(
            finding("BLOCKED", "SOURCES_REQUIRED", "validation_request.sources must be non-empty")
        )
    else:
        for index, value in enumerate(sources_value):
            source = as_object(value, f"validation_request.sources[{index}]", findings)
            if source:
                sources.append(source)

    dataset_ids: list[str] = []
    technical_ids: list[str] = []
    schema_ids: list[str] = []
    source_field_identities: list[tuple[str, str, str]] = []
    for index, source in enumerate(sources):
        dataset_id = string_value(
            source.get("dataset_id"),
            f"validation_request.sources[{index}].dataset_id",
            findings,
            blocked=True,
        )
        technical_id = string_value(
            source.get("technical_snapshot_id"),
            f"validation_request.sources[{index}].technical_snapshot_id",
            findings,
            blocked=True,
        )
        schema_id = string_value(
            source.get("schema_snapshot_id"),
            f"validation_request.sources[{index}].schema_snapshot_id",
            findings,
            blocked=True,
        )
        dataset_ids.append(dataset_id)
        technical_ids.append(technical_id)
        schema_ids.append(schema_id)
        fields = string_list(
            source.get("fields"), f"validation_request.sources[{index}].fields", findings
        )
        source_field_identities.extend(
            (dataset_id, schema_id, normalise_field(field)) for field in fields
        )

    relationships = request.get("relationship_ids", [])
    if not isinstance(relationships, list):
        findings.append(
            finding("ERROR", "RELATIONSHIPS_INVALID", "relationship_ids must be a list")
        )
        relationships = []
    relationship_ids = [str(item).strip() for item in relationships if str(item).strip()]
    if set(checks) & JOIN_CHECKS and not relationship_ids:
        findings.append(
            finding(
                "BLOCKED",
                "RELATIONSHIP_PIN_REQUIRED",
                "join validation requires at least one relationship_id",
            )
        )

    if query.get("analysis_scope") != "population":
        findings.append(
            finding("BLOCKED", "ANALYSIS_SCOPE_INVALID", "query_plan.analysis_scope must be population")
        )
    if query.get("pii_policy") != "deny":
        findings.append(
            finding("BLOCKED", "PII_POLICY_INVALID", "query_plan.pii_policy must be deny")
        )
    if query.get("output_format") != "csv":
        findings.append(
            finding(
                "BLOCKED",
                "OUTPUT_FORMAT_INVALID",
                "query_plan.output_format must be csv for jupyter-skill",
            )
        )
    if executor and query.get("profile_name") != executor:
        findings.append(
            finding(
                "BLOCKED",
                "EXECUTOR_MISMATCH",
                "authorised_executor must match query_plan.profile_name",
            )
        )

    catalog_time = as_object(catalog.get("time_range"), "catalog_plan.time_range", findings)
    query_time = as_object(query.get("time_range"), "query_plan.time_range", findings)
    compare_value(
        catalog.get("business_question"),
        query.get("business_question"),
        "business question",
        findings,
    )
    compare_value(catalog.get("grain"), query.get("grain"), "grain", findings)
    compare_value(catalog_time.get("start"), query_time.get("from"), "time range start", findings)
    compare_value(catalog_time.get("end"), query_time.get("to"), "time range end", findings)
    compare_value(catalog_time.get("timezone"), query.get("timezone"), "timezone", findings)

    columns = query.get("columns")
    observed_fields: set[str] = set()
    if not isinstance(columns, list) or not columns:
        findings.append(
            finding("BLOCKED", "QUERY_COLUMNS_REQUIRED", "query_plan.columns must be non-empty")
        )
    else:
        for index, value in enumerate(columns):
            column = as_object(value, f"query_plan.columns[{index}]", findings)
            name = normalise_field(column.get("name", ""))
            if name:
                observed_fields.add(name)
            if column.get("classification") != "non_pii":
                findings.append(
                    finding(
                        "BLOCKED",
                        "NON_PII_REQUIRED",
                        f"query_plan.columns[{index}] must have approved non_pii classification",
                    )
                )
            if not str(column.get("classification_source", "")).strip():
                findings.append(
                    finding(
                        "BLOCKED",
                        "CLASSIFICATION_EVIDENCE_REQUIRED",
                        f"query_plan.columns[{index}] is missing classification_source",
                    )
                )
    bindings_value = bridge.get("source_field_bindings")
    observed_identities: list[tuple[str, str, str]] = []
    binding_columns: list[str] = []
    if not isinstance(bindings_value, list) or not bindings_value:
        findings.append(
            finding(
                "BLOCKED",
                "SOURCE_FIELD_BINDINGS_REQUIRED",
                "query_plan.catalog_handoff.source_field_bindings must be non-empty",
            )
        )
    else:
        for index, value in enumerate(bindings_value):
            binding = as_object(
                value, f"query_plan.catalog_handoff.source_field_bindings[{index}]", findings
            )
            dataset_id = string_value(
                binding.get("dataset_id"),
                f"source_field_bindings[{index}].dataset_id",
                findings,
                blocked=True,
            )
            schema_id = string_value(
                binding.get("schema_snapshot_id"),
                f"source_field_bindings[{index}].schema_snapshot_id",
                findings,
                blocked=True,
            )
            field_name = normalise_field(
                string_value(
                    binding.get("field"),
                    f"source_field_bindings[{index}].field",
                    findings,
                    blocked=True,
                )
            )
            query_column = normalise_field(
                string_value(
                    binding.get("query_column"),
                    f"source_field_bindings[{index}].query_column",
                    findings,
                    blocked=True,
                )
            )
            observed_identities.append((dataset_id, schema_id, field_name))
            binding_columns.append(query_column)
            if query_column and query_column not in observed_fields:
                findings.append(
                    finding(
                        "BLOCKED",
                        "SOURCE_FIELD_MAPPING_MISSING",
                        f"binding query column '{query_column}' is missing from query_plan.columns",
                    )
                )
    if sorted(observed_identities) != sorted(source_field_identities):
        findings.append(
            finding(
                "BLOCKED",
                "SOURCE_FIELD_BINDING_MISMATCH",
                "source_field_bindings do not exactly cover the approved source fields",
            )
        )
    if len(binding_columns) != len(set(binding_columns)):
        findings.append(
            finding(
                "BLOCKED",
                "SOURCE_FIELD_BINDING_AMBIGUOUS",
                "each approved source field must map to a distinct query column",
            )
        )

    expected_pins = {
        "query_spec_hash": query_hash,
        "checks": checks,
        "dataset_ids": dataset_ids,
        "technical_snapshot_ids": technical_ids,
        "schema_snapshot_ids": schema_ids,
        "relationship_ids": relationship_ids,
    }
    for key, expected in expected_pins.items():
        observed = bridge.get(key)
        if isinstance(expected, list):
            if not isinstance(observed, list) or sorted(observed) != sorted(expected):
                findings.append(
                    finding(
                        "BLOCKED",
                        "HANDOFF_PIN_MISMATCH",
                        f"query_plan.catalog_handoff.{key} does not match the approved request",
                    )
                )
        elif observed != expected:
            findings.append(
                finding(
                    "BLOCKED",
                    "HANDOFF_PIN_MISMATCH",
                    f"query_plan.catalog_handoff.{key} does not match the approved request",
                )
            )

    severities = {item["severity"] for item in findings}
    if "BLOCKED" in severities:
        status = "BLOCKED"
    elif "ERROR" in severities:
        status = "FAIL"
    else:
        status = "PASS"
    return {
        "status": status,
        "handoff_allowed": status == "PASS",
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_handoff(load_json(args.handoff))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["handoff_allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
