#!/usr/bin/env python3
"""Build a canonical, approval-bound preview for a governed query request."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


REQUEST_TYPES = {"bounded_validation", "bounded_analysis"}
DELIVERY_MODES = {"chat", "csv"}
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


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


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


def require_string(spec: dict[str, Any], key: str) -> str:
    value = spec.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value.strip()


def require_list(spec: dict[str, Any], key: str) -> list[Any]:
    value = spec.get(key)
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} must be a non-empty list")
    return value


def validate_spec(spec: dict[str, Any]) -> None:
    prohibited = walk_prohibited_keys(spec)
    if prohibited:
        raise ValueError(
            "preview spec contains prohibited secret or row-sample keys: "
            + ", ".join(prohibited)
        )
    if spec.get("request_type") not in REQUEST_TYPES:
        raise ValueError(
            "request_type must be bounded_validation or bounded_analysis"
        )
    if spec.get("delivery_mode") not in DELIVERY_MODES:
        raise ValueError("delivery_mode must be chat or csv")
    if spec.get("delivery_mode") == "chat":
        chat_limit = spec.get("chat_row_limit")
        if (
            isinstance(chat_limit, bool)
            or not isinstance(chat_limit, int)
            or not 1 <= chat_limit <= 100
        ):
            raise ValueError("chat_row_limit must be an integer from 1 to 100")
    if spec.get("aggregate_only") is not True:
        raise ValueError("aggregate_only must be true")
    if spec.get("row_samples") is not False:
        raise ValueError("row_samples must be false")
    for key in (
        "business_question",
        "decision_supported",
        "grain",
        "timezone",
        "profile_name",
    ):
        require_string(spec, key)
    for key in (
        "operations",
        "partition_scope",
        "sources",
        "output_fields",
        "privacy_controls",
    ):
        require_list(spec, key)
    for index, source in enumerate(spec["sources"]):
        if not isinstance(source, dict):
            raise ValueError(f"sources[{index}] must be an object")
        for key in (
            "dataset_id",
            "technical_snapshot_id",
            "schema_snapshot_id",
            "alias",
            "path",
            "partition_style",
            "encryption",
        ):
            value = source.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"sources[{index}].{key} must be a non-empty string")
        fields = source.get("fields")
        if not isinstance(fields, list) or not fields:
            raise ValueError(f"sources[{index}].fields must be a non-empty list")


def canonical_json(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_preview(spec: dict[str, Any]) -> dict[str, Any]:
    validate_spec(spec)
    canonical = canonical_json(spec)
    digest = "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    source_labels = [
        {
            "alias": source["alias"],
            "dataset_id": source["dataset_id"],
            "schema_snapshot_id": source["schema_snapshot_id"],
            "path": source["path"],
            "partition_style": source["partition_style"],
            "encryption": source["encryption"],
            "fields": source["fields"],
        }
        for source in spec["sources"]
    ]
    return {
        "preview_version": 1,
        "query_spec_hash": digest,
        "summary": {
            "business_question": spec["business_question"],
            "decision_supported": spec["decision_supported"],
            "request_type": spec["request_type"],
            "sources": source_labels,
            "partition_scope": spec["partition_scope"],
            "operations": spec["operations"],
            "filters": spec.get("filters", []),
            "joins": spec.get("joins", []),
            "group_by": spec.get("group_by", []),
            "aggregations": spec.get("aggregations", []),
            "output_fields": spec["output_fields"],
            "grain": spec["grain"],
            "timezone": spec["timezone"],
            "delivery_mode": spec["delivery_mode"],
            "chat_row_limit": spec.get("chat_row_limit"),
            "profile_name": spec["profile_name"],
        },
        "spec": spec,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_spec", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        preview = build_preview(load_json(args.preview_spec))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(preview, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
