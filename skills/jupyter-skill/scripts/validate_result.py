#!/usr/bin/env python3
"""Validate result metadata and decide whether CSV delivery is allowed."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from validate_query_plan import is_suspicious_field, load_json, normalise_field_name


def finding(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def require_non_negative_integer(
    value: Any, label: str, findings: list[dict[str, str]]
) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        findings.append(finding("ERROR", "RESULT_METADATA_INVALID", f"{label} must be a non-negative integer"))
        return None
    return value


def validate_result(
    summary: dict[str, Any],
    expectations: dict[str, Any],
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    row_count = require_non_negative_integer(summary.get("row_count"), "row_count", findings)
    estimated_bytes = require_non_negative_integer(
        summary.get("estimated_csv_bytes"), "estimated_csv_bytes", findings
    )
    max_rows = require_non_negative_integer(
        expectations.get("max_export_rows"), "max_export_rows", findings
    )
    max_bytes = require_non_negative_integer(
        expectations.get("max_export_bytes"), "max_export_bytes", findings
    )
    if max_rows == 0:
        findings.append(finding("ERROR", "LIMIT_INVALID", "max_export_rows must be greater than zero"))
    if max_bytes == 0:
        findings.append(finding("ERROR", "LIMIT_INVALID", "max_export_bytes must be greater than zero"))
    if profile is None:
        findings.append(
            finding("BLOCKED", "EXECUTION_PROFILE_MISSING", "an approved execution profile is required")
        )
    else:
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

    columns = summary.get("columns")
    observed: dict[str, str] = {}
    column_names: list[str] = []
    if not isinstance(columns, list) or not columns:
        findings.append(finding("ERROR", "RESULT_COLUMNS_MISSING", "columns must be a non-empty list"))
    else:
        for index, column in enumerate(columns):
            if not isinstance(column, dict):
                findings.append(
                    finding("ERROR", "RESULT_COLUMN_INVALID", f"columns[{index}] must be an object")
                )
                continue
            name = str(column.get("name", "")).strip()
            normalised = normalise_field_name(name)
            if not normalised:
                findings.append(
                    finding("ERROR", "RESULT_COLUMN_NAME_MISSING", f"columns[{index}].name is required")
                )
                continue
            column_names.append(name)
            classification = str(column.get("classification", "")).strip().lower()
            source = str(column.get("classification_source", "")).strip()
            observed[normalised] = classification
            if classification != "non_pii" or not source or is_suspicious_field(name):
                findings.append(
                    finding(
                        "BLOCKED",
                        "PII_OR_UNCLASSIFIED_OUTPUT",
                        f"output field '{name}' is PII-like, unclassified, or lacks approved evidence",
                    )
                )

    required = [normalise_field_name(item) for item in expectations.get("required_columns", [])]
    for name in required:
        if name not in observed:
            findings.append(
                finding("ERROR", "REQUIRED_COLUMN_MISSING", f"required column '{name}' is missing")
            )

    null_counts = summary.get("null_counts", {})
    if not isinstance(null_counts, dict):
        findings.append(finding("ERROR", "NULL_COUNTS_INVALID", "null_counts must be an object"))
        null_counts = {}
    for name in expectations.get("non_null_columns", []):
        normalised = normalise_field_name(name)
        value = null_counts.get(name, null_counts.get(normalised))
        if value is None:
            findings.append(
                finding("ERROR", "NULL_CHECK_MISSING", f"null count for '{name}' is missing")
            )
        elif isinstance(value, bool) or not isinstance(value, int) or value < 0:
            findings.append(
                finding("ERROR", "NULL_COUNT_INVALID", f"null count for '{name}' is invalid")
            )
        elif value > 0:
            findings.append(
                finding("ERROR", "NULL_REQUIREMENT_FAILED", f"column '{name}' has {value} null values")
            )

    if expectations.get("require_unique_key"):
        duplicates = require_non_negative_integer(
            summary.get("duplicate_key_count"), "duplicate_key_count", findings
        )
        if duplicates:
            findings.append(
                finding("ERROR", "UNIQUENESS_FAILED", f"result has {duplicates} duplicate key rows")
            )

    violations = summary.get("domain_violation_counts", {})
    if not isinstance(violations, dict):
        findings.append(
            finding("ERROR", "DOMAIN_VIOLATIONS_INVALID", "domain_violation_counts must be an object")
        )
    else:
        for name, count in violations.items():
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                findings.append(
                    finding("ERROR", "DOMAIN_VIOLATION_INVALID", f"domain count for '{name}' is invalid")
                )
            elif count > 0:
                findings.append(
                    finding(
                        "ERROR",
                        "DOMAIN_VALIDATION_FAILED",
                        f"column '{name}' has {count} domain violations",
                    )
                )

    if summary.get("is_truncated") is not False:
        findings.append(
            finding("ERROR", "RESULT_TRUNCATED", "result is truncated or truncation state is unknown")
        )

    for dimension in ("reconciliation", "freshness"):
        value = summary.get(dimension)
        status = value.get("status") if isinstance(value, dict) else None
        if status == "warning":
            findings.append(
                finding("WARNING", f"{dimension.upper()}_WARNING", f"{dimension} returned a warning")
            )
        elif status != "pass":
            findings.append(
                finding("ERROR", f"{dimension.upper()}_FAILED", f"{dimension} did not pass")
            )

    if row_count is not None and max_rows is not None and row_count > max_rows:
        findings.append(
            finding(
                "BLOCKED",
                "CSV_ROW_LIMIT_EXCEEDED",
                f"result has {row_count} rows, above CSV limit of {max_rows}; a CSV file cannot be created",
            )
        )
    if estimated_bytes is not None and max_bytes is not None and estimated_bytes > max_bytes:
        findings.append(
            finding(
                "BLOCKED",
                "CSV_BYTE_LIMIT_EXCEEDED",
                f"result is estimated at {estimated_bytes} bytes, above CSV limit of {max_bytes}; a CSV file cannot be created",
            )
        )

    severities = {item["severity"] for item in findings}
    if "BLOCKED" in severities:
        status = "BLOCKED"
    elif "ERROR" in severities:
        status = "FAIL"
    elif "WARNING" in severities:
        status = "WARNING"
    else:
        status = "PASS"
    csv_allowed = status in {"PASS", "WARNING"} and not any(
        item["severity"] in {"ERROR", "BLOCKED"} for item in findings
    )
    return {
        "status": status,
        "csv_allowed": csv_allowed,
        "row_count": row_count,
        "estimated_csv_bytes": estimated_bytes,
        "max_export_rows": max_rows,
        "max_export_bytes": max_bytes,
        "columns": column_names,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_summary", type=Path)
    parser.add_argument("expectations", type=Path)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_result(
            load_json(args.result_summary),
            load_json(args.expectations),
            load_json(args.profile),
        )
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["status"] in {"PASS", "WARNING"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
