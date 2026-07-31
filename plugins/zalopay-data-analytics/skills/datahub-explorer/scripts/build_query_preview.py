#!/usr/bin/env python3
"""Build a canonical source-bound query preview for zalopay-data-analytics."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


REQUEST_TYPES = {"bounded_analysis", "bounded_validation", "bounded_sample"}
DELIVERY_MODES = {"chat", "csv", "html"}
CLASSIFICATIONS = {"non_pii", "pii", "sensitive"}
ALLOWED_OPERATIONS = {
    "bounded_analysis": {
        "count",
        "sum",
        "average",
        "minimum",
        "maximum",
        "grouped_aggregate",
    },
    "bounded_validation": {
        "value_domain",
        "join_coverage",
        "join_cardinality",
        "null_behavior",
        "duplicate_behavior",
    },
    "bounded_sample": {"sample"},
}
PROHIBITED_KEYS = {
    "access_token",
    "api_key",
    "cookie",
    "credentials",
    "password",
    "refresh_token",
    "secret",
    "token",
}
HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("preview spec must be a JSON object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def positive_int(value: Any, maximum: int | None = None) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
        and (maximum is None or value <= maximum)
    )


def walk_prohibited_keys(value: Any, path: str = "$") -> list[str]:
    matches: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if str(key).strip().lower() in PROHIBITED_KEYS:
                matches.append(child_path)
            matches.extend(walk_prohibited_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            matches.extend(walk_prohibited_keys(child, f"{path}[{index}]"))
    return matches


def canonical_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def field_reference_is_known(reference: Any, known_fields: set[str]) -> bool:
    return nonempty(reference) and str(reference) in known_fields


def validate_spec(spec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    prohibited = walk_prohibited_keys(spec)
    if prohibited:
        errors.append("preview contains credential keys: " + ", ".join(prohibited))

    if spec.get("spec_version") != 2:
        errors.append("spec_version must be 2")
    if not nonempty(spec.get("business_request_hash")) or not HASH_PATTERN.fullmatch(
        str(spec.get("business_request_hash", ""))
    ):
        errors.append("business_request_hash must be a canonical SHA-256")
    for key in ("business_question", "decision_supported", "grain", "timezone", "purpose"):
        if not nonempty(spec.get(key)):
            errors.append(f"{key} must be a non-empty string")
    request_type = spec.get("request_type")
    if request_type not in REQUEST_TYPES:
        errors.append(f"request_type must be one of {sorted(REQUEST_TYPES)}")
    if spec.get("delivery_mode") not in DELIVERY_MODES:
        errors.append(f"delivery_mode must be one of {sorted(DELIVERY_MODES)}")

    sources = spec.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("sources must be a non-empty list")
        sources = []
    field_classifications: list[str] = []
    known_fields: set[str] = set()
    for source_index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"sources[{source_index}] must be an object")
            continue
        for key in (
            "dataset_id",
            "technical_snapshot_id",
            "schema_snapshot_id",
            "alias",
            "path",
            "partition_style",
            "encryption",
        ):
            if not nonempty(source.get(key)):
                errors.append(f"sources[{source_index}].{key} must be non-empty")
        fields = source.get("fields")
        if not isinstance(fields, list) or not fields:
            errors.append(f"sources[{source_index}].fields must be a non-empty list")
            continue
        for field_index, field in enumerate(fields):
            if not isinstance(field, dict) or not nonempty(field.get("name")):
                errors.append(f"sources[{source_index}].fields[{field_index}] needs name")
                continue
            classification = field.get("classification")
            if classification not in CLASSIFICATIONS:
                errors.append(
                    f"sources[{source_index}].fields[{field_index}] classification is invalid"
                )
            else:
                field_classifications.append(classification)
            if not nonempty(field.get("classification_evidence")):
                errors.append(
                    f"sources[{source_index}].fields[{field_index}] needs classification_evidence"
                )
            else:
                field_name = str(field["name"])
                known_fields.add(field_name)
                known_fields.add(f"{source.get('alias')}.{field_name}")

    partitions = spec.get("partition_scope")
    if not isinstance(partitions, list) or not partitions:
        errors.append("partition_scope must be explicit and non-empty")
    for key in ("operations", "output_fields"):
        value = spec.get(key)
        if not isinstance(value, list) or not value:
            errors.append(f"{key} must be a non-empty list")
    operations = spec.get("operations")
    if isinstance(operations, list) and request_type in ALLOWED_OPERATIONS:
        unsupported = sorted(set(operations) - ALLOWED_OPERATIONS[request_type])
        if unsupported:
            errors.append(
                f"unsupported operations for {request_type}: " + ", ".join(unsupported)
            )

    filters = spec.get("filters")
    if not isinstance(filters, list):
        errors.append("filters must be a list")
        filters = []
    for index, item in enumerate(filters):
        if not isinstance(item, dict):
            errors.append(f"filters[{index}] must be an object")
            continue
        reference = item.get("field", item.get("column"))
        if not field_reference_is_known(reference, known_fields):
            errors.append(f"filters[{index}] references an undeclared field")
        if not nonempty(item.get("operator")):
            errors.append(f"filters[{index}].operator is required")

    joins = spec.get("joins")
    if not isinstance(joins, list):
        errors.append("joins must be a list")
        joins = []
    for index, item in enumerate(joins):
        if not isinstance(item, dict):
            errors.append(f"joins[{index}] must be an object")
            continue
        for key in ("left_field", "right_field"):
            if not field_reference_is_known(item.get(key), known_fields):
                errors.append(f"joins[{index}].{key} references an undeclared field")

    group_by = spec.get("group_by")
    if not isinstance(group_by, list):
        errors.append("group_by must be a list")
        group_by = []
    for index, reference in enumerate(group_by):
        if not field_reference_is_known(reference, known_fields):
            errors.append(f"group_by[{index}] references an undeclared field")

    aggregations = spec.get("aggregations")
    if not isinstance(aggregations, list):
        errors.append("aggregations must be a list")
        aggregations = []
    derived_outputs: set[str] = set()
    for index, item in enumerate(aggregations):
        if not isinstance(item, dict):
            errors.append(f"aggregations[{index}] must be an object")
            continue
        reference = item.get("field", item.get("column"))
        if reference not in (None, "*") and not field_reference_is_known(
            reference, known_fields
        ):
            errors.append(f"aggregations[{index}] references an undeclared field")
        output = item.get("output", item.get("alias"))
        if not nonempty(output):
            errors.append(f"aggregations[{index}] needs output")
        else:
            derived_outputs.add(str(output))

    output_fields = spec.get("output_fields")
    if isinstance(output_fields, list):
        for index, reference in enumerate(output_fields):
            if not field_reference_is_known(
                reference, known_fields | derived_outputs
            ):
                errors.append(f"output_fields[{index}] is not declared or derived")

    sample = spec.get("sample")
    if request_type == "bounded_sample":
        if not isinstance(sample, dict):
            errors.append("bounded_sample requires sample policy")
        else:
            if not positive_int(sample.get("max_rows"), 100):
                errors.append("sample.max_rows must be an integer from 1 to 100")
            if not nonempty(sample.get("reason")):
                errors.append("sample.reason is required")
            if sample.get("local_only") is not True:
                errors.append("sample.local_only must be true")
    elif sample not in (None, {}):
        errors.append("sample policy is allowed only for bounded_sample")

    handling = spec.get("data_handling")
    contains_restricted = any(item in {"pii", "sensitive"} for item in field_classifications)
    if not isinstance(handling, dict):
        errors.append("data_handling must be an object")
    else:
        if handling.get("contains_restricted_data") is not contains_restricted:
            errors.append("data_handling.contains_restricted_data must match field classifications")
        if not isinstance(handling.get("local_materialization_requested"), bool):
            errors.append("data_handling.local_materialization_requested must be boolean")
        if contains_restricted and handling.get("authorization_required") is not True:
            errors.append("restricted fields require authorization_required=true")
        if spec.get("delivery_mode") == "chat" and handling.get("raw_values_in_chat") is not False:
            errors.append("chat delivery must set raw_values_in_chat=false")

    limits = spec.get("limits")
    if not isinstance(limits, dict):
        errors.append("limits must be an object")
    else:
        for key in ("max_result_rows", "max_result_bytes"):
            if not positive_int(limits.get(key)):
                errors.append(f"limits.{key} must be a positive integer")

    return errors


def build_preview(spec: dict[str, Any]) -> dict[str, Any]:
    errors = validate_spec(spec)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "preview_version": 2,
        "query_spec_hash": canonical_hash(spec),
        "spec": spec,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_spec", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        preview = build_preview(load_json(args.preview_spec))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(preview, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
