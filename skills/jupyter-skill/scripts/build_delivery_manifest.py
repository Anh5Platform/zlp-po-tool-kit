#!/usr/bin/env python3
"""Verify an allowed CSV and create a provenance-only delivery manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


PROHIBITED_INPUT_KEYS = {
    "api_key",
    "credential",
    "credentials",
    "password",
    "row_sample",
    "sample",
    "secret",
    "token",
}

REQUIRED_INPUT_KEYS = {
    "artifact_path",
    "business_question",
    "decision_supported",
    "source",
    "partitions",
    "grain",
    "timezone",
    "query_summary",
}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def csv_shape(path: Path) -> tuple[list[str], int]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ValueError("CSV is empty") from exc
        return header, sum(1 for _ in reader)


def build_manifest(
    report: dict[str, Any], delivery: dict[str, Any], approve_warnings: bool = False
) -> dict[str, Any]:
    status = report.get("status")
    if status in {"FAIL", "BLOCKED"} or not report.get("csv_allowed"):
        raise ValueError("validation contains a non-overridable failure; CSV delivery is forbidden")
    if status == "WARNING" and not approve_warnings:
        raise ValueError("validation warnings require explicit approval")

    prohibited = sorted(PROHIBITED_INPUT_KEYS & {str(key).lower() for key in delivery})
    if prohibited:
        raise ValueError(f"delivery input contains prohibited keys: {', '.join(prohibited)}")
    missing = sorted(key for key in REQUIRED_INPUT_KEYS if key not in delivery)
    if missing:
        raise ValueError(f"delivery input is missing: {', '.join(missing)}")

    artifact = Path(str(delivery["artifact_path"])).expanduser().resolve()
    if not artifact.is_file() or artifact.suffix.lower() != ".csv":
        raise ValueError("artifact_path must point to an existing CSV file")
    actual_bytes = artifact.stat().st_size
    max_bytes = report.get("max_export_bytes")
    if not isinstance(max_bytes, int) or actual_bytes > max_bytes:
        raise ValueError("actual CSV size exceeds the validated byte limit")

    header, actual_rows = csv_shape(artifact)
    expected_rows = report.get("row_count")
    expected_columns = report.get("columns")
    if actual_rows != expected_rows:
        raise ValueError(
            f"CSV row count {actual_rows} does not match validated result count {expected_rows}"
        )
    if header != expected_columns:
        raise ValueError("CSV header does not match the validated result columns")
    max_rows = report.get("max_export_rows")
    if not isinstance(max_rows, int) or actual_rows > max_rows:
        raise ValueError("actual CSV row count exceeds the validated row limit")

    return {
        "artifact_name": artifact.name,
        "artifact_bytes": actual_bytes,
        "sha256": sha256(artifact),
        "row_count": actual_rows,
        "column_count": len(header),
        "columns": header,
        "validation_status": status,
        "validation_findings": report.get("findings", []),
        "business_question": delivery["business_question"],
        "decision_supported": delivery["decision_supported"],
        "source": delivery["source"],
        "partitions": delivery["partitions"],
        "grain": delivery["grain"],
        "timezone": delivery["timezone"],
        "query_summary": delivery["query_summary"],
        "limitations": delivery.get("limitations", []),
        "unresolved_questions": delivery.get("unresolved_questions", []),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation_report", type=Path)
    parser.add_argument("delivery_input", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--approve-warnings", action="store_true")
    args = parser.parse_args(argv)
    try:
        manifest = build_manifest(
            load_json(args.validation_report),
            load_json(args.delivery_input),
            approve_warnings=args.approve_warnings,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    args.output.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Created delivery manifest: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
