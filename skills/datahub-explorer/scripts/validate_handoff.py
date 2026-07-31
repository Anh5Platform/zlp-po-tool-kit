#!/usr/bin/env python3
"""Validate a DataHub Explorer handoff to zalopay-data-analytics."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from build_query_preview import canonical_hash, validate_spec, walk_prohibited_keys
except ModuleNotFoundError:
    sibling = Path(__file__).with_name("build_query_preview.py")
    specification = importlib.util.spec_from_file_location("build_query_preview", sibling)
    if specification is None or specification.loader is None:
        raise
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    canonical_hash = module.canonical_hash
    validate_spec = module.validate_spec
    walk_prohibited_keys = module.walk_prohibited_keys


HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
NON_HUMAN = re.compile(r"^(?:ai|agent|assistant|bot|model)(?:$|[-_: ])", re.I)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("handoff must be a JSON object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def timestamp(value: Any) -> bool:
    if not nonempty(value):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() is not None


def validate_handoff(envelope: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    prohibited = walk_prohibited_keys(envelope)
    if prohibited:
        errors.append("handoff contains credential keys: " + ", ".join(prohibited))
    if envelope.get("handoff_version") != 3:
        errors.append("handoff_version must be 3")
    if envelope.get("source_skill") != "build-datahub-catalog":
        errors.append("source_skill must be build-datahub-catalog")
    if envelope.get("target_skill") != "zalopay-data-analytics":
        errors.append("target_skill must be zalopay-data-analytics")

    catalog = envelope.get("catalog_plan")
    if not isinstance(catalog, dict):
        errors.append("catalog_plan must be an object")
        catalog = {}
    if catalog.get("decision") not in {"READY", "READY_WITH_GAPS"}:
        errors.append("catalog_plan.decision must be READY or READY_WITH_GAPS")

    preview = envelope.get("query_preview")
    if not isinstance(preview, dict):
        errors.append("query_preview must be an object")
        preview = {}
    spec = preview.get("spec")
    if not isinstance(spec, dict):
        errors.append("query_preview.spec must be an object")
        spec = {}
    else:
        errors.extend(validate_spec(spec))
    query_hash = preview.get("query_spec_hash")
    if not isinstance(query_hash, str) or not HASH_PATTERN.fullmatch(query_hash):
        errors.append("query_preview.query_spec_hash is invalid")
    elif spec and query_hash != canonical_hash(spec):
        errors.append("query_preview.query_spec_hash does not match canonical spec")
    if preview.get("preview_version") != 2:
        errors.append("query_preview.preview_version must be 2")

    approval = envelope.get("approval")
    if not isinstance(approval, dict):
        errors.append("approval must be an object")
        approval = {}
    if approval.get("approved") is not True:
        errors.append("explicit query approval is required")
    approved_by = approval.get("approved_by")
    if not nonempty(approved_by) or NON_HUMAN.search(str(approved_by)):
        errors.append("approval.approved_by must identify a human")
    if not timestamp(approval.get("approved_at")):
        errors.append("approval.approved_at must be timezone-aware")
    if approval.get("approved_query_spec_hash") != query_hash:
        errors.append("approval must bind the canonical query hash")
    if approval.get("business_request_hash") != spec.get("business_request_hash"):
        errors.append("approval must bind the business request")

    pins = catalog.get("dataset_pins")
    expected_pins = [
        {
            "dataset_id": source.get("dataset_id"),
            "technical_snapshot_id": source.get("technical_snapshot_id"),
            "schema_snapshot_id": source.get("schema_snapshot_id"),
        }
        for source in spec.get("sources", [])
        if isinstance(source, dict)
    ]
    if pins != expected_pins:
        errors.append("catalog dataset pins must exactly match preview sources")

    if catalog.get("decision") == "READY_WITH_GAPS":
        gaps = catalog.get("gaps")
        if not isinstance(gaps, list) or not gaps:
            errors.append("READY_WITH_GAPS requires explicit gaps")
        if spec.get("request_type") != "bounded_validation":
            errors.append("READY_WITH_GAPS permits bounded_validation only")

    return {
        "status": "PASS" if not errors else "BLOCKED",
        "handoff_allowed": not errors,
        "query_spec_hash": query_hash if not errors else None,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = validate_handoff(load_json(args.handoff))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        report = {"status": "BLOCKED", "handoff_allowed": False, "errors": [str(exc)]}
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["handoff_allowed"] else 1


if __name__ == "__main__":
    sys.exit(main())
