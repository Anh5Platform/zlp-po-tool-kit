#!/usr/bin/env python3
"""Validate that an approved Explorer handoff can be translated into bounded Spark."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ALLOWED_REQUEST_TYPES = {"bounded_validation", "bounded_analysis"}
ALLOWED_ANALYSIS_OPERATIONS = {
    "count",
    "sum",
    "average",
    "minimum",
    "maximum",
    "grouped_aggregate",
}
ALLOWED_VALIDATION_OPERATIONS = {
    "value_domain",
    "join_coverage",
    "join_cardinality",
    "null_behavior",
    "duplicate_behavior",
}
ALLOWED_AGGREGATIONS = {"count", "count_distinct", "sum", "avg", "min", "max"}
ALLOWED_OPERATORS = {"eq", "in", "gt", "gte", "lt", "lte", "contains"}
ALLOWED_JOIN_TYPES = {"inner", "left"}
ALLOWED_PARTITIONS = {"ym_ymd", "bare_ym_ymd", "partition_date"}
ALLOWED_ENCRYPTION = {"plain", "pme"}
ALIAS_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def finding(code: str, message: str) -> dict[str, str]:
    return {"severity": "BLOCKED", "code": code, "message": message}


def normalise(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def validate_execution(
    handoff: dict[str, Any],
    handoff_report: dict[str, Any],
    query_report: dict[str, Any],
) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    if handoff_report.get("status") != "PASS" or handoff_report.get("handoff_allowed") is not True:
        findings.append(finding("HANDOFF_NOT_APPROVED", "Explorer handoff validation must pass"))
    if query_report.get("status") != "PASS" or query_report.get("query_allowed") is not True:
        findings.append(finding("QUERY_PLAN_NOT_APPROVED", "Jupyter query-plan validation must pass"))

    request = handoff.get("execution_request")
    preview = handoff.get("query_preview")
    approval = handoff.get("approval")
    query = handoff.get("query_plan")
    if not all(isinstance(value, dict) for value in (request, preview, approval, query)):
        findings.append(finding("HANDOFF_SHAPE_INVALID", "required handoff objects are missing"))
        return {
            "status": "BLOCKED",
            "execution_allowed": False,
            "query_spec_hash": None,
            "findings": findings,
        }

    query_hash = request.get("query_spec_hash")
    hashes = {
        query_hash,
        preview.get("query_spec_hash"),
        approval.get("approved_query_spec_hash"),
        query.get("catalog_handoff", {}).get("query_spec_hash"),
    }
    if None in hashes or len(hashes) != 1:
        findings.append(
            finding(
                "QUERY_HASH_MISMATCH",
                "request, preview, approval, and query plan must use the same query hash",
            )
        )

    request_type = request.get("request_type")
    if request_type not in ALLOWED_REQUEST_TYPES:
        findings.append(finding("REQUEST_TYPE_INVALID", "unsupported request type"))
    operations = request.get("operations")
    if not isinstance(operations, list) or not operations:
        findings.append(finding("OPERATIONS_MISSING", "operations must be a non-empty list"))
        operations = []
    allowed_operations = (
        ALLOWED_ANALYSIS_OPERATIONS
        if request_type == "bounded_analysis"
        else ALLOWED_VALIDATION_OPERATIONS
    )
    unsupported_operations = sorted(set(operations) - allowed_operations)
    if unsupported_operations:
        findings.append(
            finding(
                "OPERATION_NOT_ALLOWED",
                "unsupported operation: " + ", ".join(unsupported_operations),
            )
        )
    if request.get("aggregate_only") is not True or request.get("row_samples") is not False:
        findings.append(finding("AGGREGATE_ONLY_REQUIRED", "raw or sampled rows are forbidden"))

    query_columns = query.get("columns", [])
    declared_columns = {
        normalise(item.get("name"))
        for item in query_columns
        if isinstance(item, dict) and item.get("name")
    }
    bridge = query.get("catalog_handoff", {})
    bindings = bridge.get("source_field_bindings", [])
    binding_by_identity: dict[tuple[str, str, str], str] = {}
    if not isinstance(bindings, list) or not bindings:
        findings.append(finding("BINDINGS_MISSING", "source field bindings are required"))
        bindings = []
    for item in bindings:
        if not isinstance(item, dict):
            findings.append(finding("BINDING_INVALID", "source field binding must be an object"))
            continue
        identity = (
            str(item.get("dataset_id", "")).strip(),
            str(item.get("schema_snapshot_id", "")).strip(),
            normalise(item.get("field")),
        )
        query_column = normalise(item.get("query_column"))
        if not all(identity) or not query_column:
            findings.append(finding("BINDING_INVALID", "source field binding is incomplete"))
        elif query_column not in declared_columns:
            findings.append(
                finding("BINDING_COLUMN_MISSING", f"bound column '{query_column}' is undeclared")
            )
        binding_by_identity[identity] = query_column

    sources = request.get("sources")
    aliases: set[str] = set()
    source_by_alias: dict[str, dict[str, Any]] = {}
    approved_query_columns: set[str] = set()
    if not isinstance(sources, list) or not sources:
        findings.append(finding("SOURCES_MISSING", "at least one source is required"))
        sources = []
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            findings.append(finding("SOURCE_INVALID", f"sources[{index}] must be an object"))
            continue
        alias = str(source.get("alias", "")).strip()
        if not ALIAS_PATTERN.fullmatch(alias) or alias in aliases:
            findings.append(finding("SOURCE_ALIAS_INVALID", f"sources[{index}].alias is invalid"))
        aliases.add(alias)
        source_by_alias[alias] = source
        path = str(source.get("path", "")).strip()
        if not path.startswith("hdfs://"):
            findings.append(finding("SOURCE_PATH_INVALID", f"sources[{index}] path must be HDFS"))
        if source.get("partition_style") not in ALLOWED_PARTITIONS:
            findings.append(
                finding("PARTITION_STYLE_INVALID", f"sources[{index}] partition style is unsupported")
            )
        if source.get("encryption") not in ALLOWED_ENCRYPTION:
            findings.append(
                finding("ENCRYPTION_INVALID", f"sources[{index}] encryption is unsupported")
            )
        fields = source.get("fields")
        if not isinstance(fields, list) or not fields:
            findings.append(finding("SOURCE_FIELDS_MISSING", f"sources[{index}] fields are required"))
            continue
        for field in fields:
            identity = (
                str(source.get("dataset_id", "")).strip(),
                str(source.get("schema_snapshot_id", "")).strip(),
                normalise(field),
            )
            bound = binding_by_identity.get(identity)
            if not bound:
                findings.append(
                    finding(
                        "SOURCE_FIELD_UNBOUND",
                        f"approved source field '{field}' has no exact query-plan binding",
                    )
                )
            else:
                approved_query_columns.add(bound)

    filters = request.get("filters", [])
    if not isinstance(filters, list):
        findings.append(finding("FILTERS_INVALID", "filters must be a list"))
        filters = []
    for index, item in enumerate(filters):
        if not isinstance(item, dict):
            findings.append(finding("FILTER_INVALID", f"filters[{index}] must be an object"))
            continue
        column = normalise(item.get("column"))
        if column not in approved_query_columns:
            findings.append(finding("FILTER_FIELD_UNAPPROVED", f"filter field '{column}' is not bound"))
        if item.get("operator") not in ALLOWED_OPERATORS:
            findings.append(finding("FILTER_OPERATOR_INVALID", f"filters[{index}] operator is invalid"))
        if "value" not in item:
            findings.append(finding("FILTER_VALUE_MISSING", f"filters[{index}] value is required"))

    joins = request.get("joins", [])
    if not isinstance(joins, list):
        findings.append(finding("JOINS_INVALID", "joins must be a list"))
        joins = []
    for index, item in enumerate(joins):
        if not isinstance(item, dict):
            findings.append(finding("JOIN_INVALID", f"joins[{index}] must be an object"))
            continue
        if item.get("left_alias") not in source_by_alias or item.get("right_alias") not in source_by_alias:
            findings.append(finding("JOIN_SOURCE_INVALID", f"joins[{index}] references an unknown source"))
        if item.get("how") not in ALLOWED_JOIN_TYPES:
            findings.append(finding("JOIN_TYPE_INVALID", f"joins[{index}] type is unsupported"))
        for side in ("left", "right"):
            alias = item.get(f"{side}_alias")
            source = source_by_alias.get(alias, {})
            identity = (
                str(source.get("dataset_id", "")).strip(),
                str(source.get("schema_snapshot_id", "")).strip(),
                normalise(item.get(f"{side}_column")),
            )
            if identity not in binding_by_identity:
                findings.append(
                    finding("JOIN_FIELD_UNAPPROVED", f"joins[{index}] {side} field is not bound")
                )

    group_by = request.get("group_by", [])
    if not isinstance(group_by, list):
        findings.append(finding("GROUP_BY_INVALID", "group_by must be a list"))
        group_by = []
    for column in group_by:
        if normalise(column) not in approved_query_columns:
            findings.append(
                finding("GROUP_FIELD_UNAPPROVED", f"group field '{column}' is not a bound source field")
            )

    aggregations = request.get("aggregations", [])
    if not isinstance(aggregations, list) or not aggregations:
        findings.append(finding("AGGREGATIONS_MISSING", "at least one aggregation is required"))
        aggregations = []
    aggregate_aliases: set[str] = set()
    for index, item in enumerate(aggregations):
        if not isinstance(item, dict):
            findings.append(finding("AGGREGATION_INVALID", f"aggregations[{index}] must be an object"))
            continue
        function = item.get("function")
        column = normalise(item.get("column"))
        alias = normalise(item.get("alias"))
        if function not in ALLOWED_AGGREGATIONS:
            findings.append(
                finding("AGGREGATION_FUNCTION_INVALID", f"aggregations[{index}] function is invalid")
            )
        if item.get("column") != "*" and column not in approved_query_columns:
            findings.append(
                finding("AGGREGATION_FIELD_UNAPPROVED", f"aggregation field '{column}' is not bound")
            )
        if not alias or alias not in declared_columns:
            findings.append(
                finding("AGGREGATION_ALIAS_INVALID", f"aggregations[{index}] alias is undeclared")
            )
        aggregate_aliases.add(alias)

    output_fields = request.get("output_fields")
    if not isinstance(output_fields, list) or not output_fields:
        findings.append(finding("OUTPUT_FIELDS_MISSING", "output_fields must be non-empty"))
        output_fields = []
    allowed_output = {normalise(item) for item in group_by} | aggregate_aliases
    if {normalise(item) for item in output_fields} != allowed_output:
        findings.append(
            finding(
                "OUTPUT_FIELDS_MISMATCH",
                "output fields must exactly equal grouped fields and aggregate aliases",
            )
        )

    status = "PASS" if not findings else "BLOCKED"
    return {
        "status": status,
        "execution_allowed": status == "PASS",
        "query_spec_hash": query_hash,
        "approved_query_columns": sorted(approved_query_columns),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("handoff_validation", type=Path)
    parser.add_argument("query_plan_validation", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_execution(
            load_json(args.handoff),
            load_json(args.handoff_validation),
            load_json(args.query_plan_validation),
        )
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["execution_allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
