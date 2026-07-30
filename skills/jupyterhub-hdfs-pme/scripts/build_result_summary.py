#!/usr/bin/env python3
"""Build the Jupyter result-summary contract from aggregate execution metadata."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_KEYS = {
    "query_spec_hash",
    "source_match_count",
    "row_count",
    "estimated_csv_bytes",
    "columns",
    "null_counts",
    "duplicate_key_count",
    "domain_violation_counts",
    "reconciliation",
    "freshness",
    "is_truncated",
}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def build_summary(metadata: dict[str, Any]) -> dict[str, Any]:
    missing = sorted(REQUIRED_KEYS - set(metadata))
    if missing:
        raise ValueError("execution metadata is missing: " + ", ".join(missing))
    for key in (
        "source_match_count",
        "row_count",
        "estimated_csv_bytes",
        "duplicate_key_count",
    ):
        value = metadata[key]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{key} must be a non-negative integer")
    if metadata["is_truncated"] is not False:
        raise ValueError("truncated execution metadata cannot produce a deliverable summary")
    columns = metadata["columns"]
    if not isinstance(columns, list) or not columns:
        raise ValueError("columns must be a non-empty list")
    for index, column in enumerate(columns):
        if not isinstance(column, dict):
            raise ValueError(f"columns[{index}] must be an object")
        if column.get("classification") != "non_pii":
            raise ValueError(f"columns[{index}] is not approved non_pii")
        if not str(column.get("classification_source", "")).strip():
            raise ValueError(f"columns[{index}] is missing classification evidence")
    return {
        "row_count": metadata["row_count"],
        "estimated_csv_bytes": metadata["estimated_csv_bytes"],
        "columns": columns,
        "null_counts": metadata["null_counts"],
        "duplicate_key_count": metadata["duplicate_key_count"],
        "domain_violation_counts": metadata["domain_violation_counts"],
        "reconciliation": metadata["reconciliation"],
        "freshness": metadata["freshness"],
        "is_truncated": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("execution_metadata", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        summary = build_summary(load_json(args.execution_metadata))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
