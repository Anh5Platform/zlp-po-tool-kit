#!/usr/bin/env python3
"""Validate a structured Jupyter query plan before executable code is created."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SUSPICIOUS_FIELD_PATTERNS = (
    re.compile(r"(^|_)(email|e_mail)($|_)"),
    re.compile(r"(^|_)(phone|mobile|msisdn)($|_)"),
    re.compile(r"(^|_)(first_name|last_name|full_name)($|_)"),
    re.compile(r"(^|_)(date_of_birth|birth_date|dob)($|_)"),
    re.compile(r"(^|_)(address|street_address|postal_address)($|_)"),
    re.compile(r"(^|_)(passport|national_id|tax_id|identity_number)($|_)"),
    re.compile(r"(^|_)(user_id|customer_id|person_id|account_id|card_id|device_id)($|_)"),
    re.compile(r"(^|_)(ip_address|ipv4|ipv6|cookie_id|advertising_id)($|_)"),
    re.compile(r"(^|_)(latitude|longitude|gps|geolocation)($|_)"),
    re.compile(r"(^|_)(password|secret|access_token|refresh_token|api_key)($|_)"),
)

REQUIRED_STRING_FIELDS = (
    "business_question",
    "decision_supported",
    "source",
    "grain",
    "timezone",
)

ALLOWED_USES = {
    "select",
    "filter",
    "join",
    "group_by",
    "sort",
    "window",
    "partition",
    "calculate",
    "output",
}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def normalise_field_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def is_suspicious_field(name: str) -> bool:
    normalised = normalise_field_name(name)
    return any(pattern.search(normalised) for pattern in SUSPICIOUS_FIELD_PATTERNS)


def finding(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def validate_columns(columns: Any) -> tuple[list[dict[str, str]], set[str]]:
    findings: list[dict[str, str]] = []
    declared: set[str] = set()
    if not isinstance(columns, list) or not columns:
        return [finding("BLOCKED", "FIELDS_MISSING", "columns must be a non-empty list")], declared

    for index, column in enumerate(columns):
        label = f"columns[{index}]"
        if not isinstance(column, dict):
            findings.append(finding("BLOCKED", "FIELD_INVALID", f"{label} must be an object"))
            continue
        name = str(column.get("name", "")).strip()
        normalised = normalise_field_name(name)
        if not name or not normalised:
            findings.append(finding("BLOCKED", "FIELD_NAME_MISSING", f"{label}.name is required"))
            continue
        if normalised in declared:
            findings.append(finding("ERROR", "FIELD_DUPLICATE", f"field '{name}' is declared more than once"))
        declared.add(normalised)

        classification = str(column.get("classification", "")).strip().lower()
        if classification != "non_pii":
            findings.append(
                finding(
                    "BLOCKED",
                    "PII_OR_UNCLASSIFIED_FIELD",
                    f"field '{name}' must have approved classification 'non_pii'",
                )
            )
        classification_source = str(column.get("classification_source", "")).strip()
        if not classification_source:
            findings.append(
                finding(
                    "BLOCKED",
                    "CLASSIFICATION_EVIDENCE_MISSING",
                    f"field '{name}' is missing classification_source",
                )
            )
        if is_suspicious_field(name):
            findings.append(
                finding(
                    "BLOCKED",
                    "SUSPICIOUS_PII_FIELD",
                    f"field '{name}' resembles PII or a credential and cannot be queried",
                )
            )

        uses = column.get("uses", [])
        if not isinstance(uses, list) or not uses:
            findings.append(finding("ERROR", "FIELD_USES_MISSING", f"field '{name}' must declare uses"))
        else:
            unknown = sorted({str(item) for item in uses} - ALLOWED_USES)
            if unknown:
                findings.append(
                    finding(
                        "ERROR",
                        "FIELD_USE_INVALID",
                        f"field '{name}' has unsupported uses: {', '.join(unknown)}",
                    )
                )
    return findings, declared


def validate_references(plan: dict[str, Any], declared: set[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for index, item in enumerate(plan.get("filters", [])):
        if not isinstance(item, dict):
            findings.append(finding("ERROR", "FILTER_INVALID", f"filters[{index}] must be an object"))
            continue
        column = normalise_field_name(item.get("column", ""))
        if not column or column not in declared:
            findings.append(
                finding(
                    "BLOCKED",
                    "UNDECLARED_FILTER_FIELD",
                    f"filters[{index}] refers to a field absent from columns",
                )
            )
        if str(item.get("value_classification", "")).strip().lower() != "non_pii":
            findings.append(
                finding(
                    "BLOCKED",
                    "PII_OR_UNCLASSIFIED_FILTER_VALUE",
                    f"filters[{index}] value must have approved classification 'non_pii'",
                )
            )
        if not str(item.get("classification_source", "")).strip():
            findings.append(
                finding(
                    "BLOCKED",
                    "FILTER_VALUE_EVIDENCE_MISSING",
                    f"filters[{index}] is missing classification_source for its value",
                )
            )

    for index, item in enumerate(plan.get("joins", [])):
        if not isinstance(item, dict):
            findings.append(finding("ERROR", "JOIN_INVALID", f"joins[{index}] must be an object"))
            continue
        for key in ("left_column", "right_column"):
            column = normalise_field_name(item.get(key, ""))
            if not column or column not in declared:
                findings.append(
                    finding(
                        "BLOCKED",
                        "UNDECLARED_JOIN_FIELD",
                        f"joins[{index}].{key} refers to a field absent from columns",
                    )
                )
    return findings


def positive_integer(plan: dict[str, Any], key: str, findings: list[dict[str, str]]) -> int | None:
    value = plan.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        findings.append(finding("ERROR", "LIMIT_INVALID", f"{key} must be a positive integer"))
        return None
    return value


def validate_plan(
    plan: dict[str, Any], profile: dict[str, Any] | None = None
) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    for key in REQUIRED_STRING_FIELDS:
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            findings.append(finding("ERROR", "REQUIRED_INPUT_MISSING", f"{key} is required"))

    time_range = plan.get("time_range")
    if not isinstance(time_range, dict) or not time_range.get("from") or not time_range.get("to"):
        findings.append(
            finding("ERROR", "TIME_RANGE_MISSING", "time_range.from and time_range.to are required")
        )

    if str(plan.get("pii_policy", "")).lower() != "deny":
        findings.append(
            finding("BLOCKED", "PII_POLICY_INVALID", "pii_policy must be 'deny' and cannot be overridden")
        )
    if str(plan.get("analysis_scope", "")).strip().lower() != "population":
        findings.append(
            finding(
                "BLOCKED",
                "INDIVIDUAL_OR_UNKNOWN_SCOPE",
                "analysis_scope must be 'population'; individual-scoped analysis is prohibited",
            )
        )
    if str(plan.get("output_format", "")).lower() != "csv":
        findings.append(finding("ERROR", "OUTPUT_FORMAT_INVALID", "output_format must be 'csv'"))

    if profile is None:
        findings.append(
            finding(
                "BLOCKED",
                "EXECUTION_PROFILE_MISSING",
                "an approved execution profile is required",
            )
        )
    else:
        profile_name = str(profile.get("profile_name", "")).strip()
        if not profile_name or str(plan.get("profile_name", "")).strip() != profile_name:
            findings.append(
                finding(
                    "BLOCKED",
                    "EXECUTION_PROFILE_MISMATCH",
                    "query plan profile_name must match the approved execution profile",
                )
            )

    column_findings, declared = validate_columns(plan.get("columns"))
    findings.extend(column_findings)
    findings.extend(validate_references(plan, declared))

    max_rows = positive_integer(plan, "max_export_rows", findings)
    max_bytes = positive_integer(plan, "max_export_bytes", findings)
    if profile is not None:
        if max_rows != profile.get("max_export_rows"):
            findings.append(
                finding(
                    "BLOCKED",
                    "PROFILE_ROW_LIMIT_MISMATCH",
                    "max_export_rows must exactly match the approved execution profile",
                )
            )
        if max_bytes != profile.get("max_export_bytes"):
            findings.append(
                finding(
                    "BLOCKED",
                    "PROFILE_BYTE_LIMIT_MISMATCH",
                    "max_export_bytes must exactly match the approved execution profile",
                )
            )
    expected_rows = plan.get("expected_output_rows")
    if expected_rows is not None:
        if isinstance(expected_rows, bool) or not isinstance(expected_rows, int) or expected_rows < 0:
            findings.append(
                finding("ERROR", "EXPECTED_ROWS_INVALID", "expected_output_rows must be a non-negative integer")
            )
        elif max_rows is not None and expected_rows > max_rows:
            findings.append(
                finding(
                    "BLOCKED",
                    "EXPECTED_CSV_LIMIT_EXCEEDED",
                    f"expected output of {expected_rows} rows exceeds CSV limit of {max_rows}; do not execute until the query plan is narrowed",
                )
            )

    expected_bytes = plan.get("expected_output_bytes")
    if expected_bytes is not None:
        if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int) or expected_bytes < 0:
            findings.append(
                finding(
                    "ERROR",
                    "EXPECTED_BYTES_INVALID",
                    "expected_output_bytes must be a non-negative integer",
                )
            )
        elif max_bytes is not None and expected_bytes > max_bytes:
            findings.append(
                finding(
                    "BLOCKED",
                    "EXPECTED_CSV_LIMIT_EXCEEDED",
                    f"expected output of {expected_bytes} bytes exceeds CSV limit of {max_bytes}; do not execute until the query plan is narrowed",
                )
            )

    if any(item["severity"] == "BLOCKED" for item in findings):
        status = "BLOCKED"
    elif any(item["severity"] == "ERROR" for item in findings):
        status = "FAIL"
    else:
        status = "PASS"
    return {"status": status, "query_allowed": status == "PASS", "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query_plan", type=Path)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_plan(load_json(args.query_plan), load_json(args.profile))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
