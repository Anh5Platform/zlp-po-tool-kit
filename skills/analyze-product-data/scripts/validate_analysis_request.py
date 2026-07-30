#!/usr/bin/env python3
"""Validate and fingerprint a governed product-analysis request."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


MODES = {"diagnose_metric", "design_measurement", "build_readout"}
OUTPUT_MODES = {
    "chat",
    "csv",
    "html",
    "notebook",
    "dashboard_spec",
    "measurement_spec",
}
DATA_REQUIRED_MODES = {"diagnose_metric", "build_readout"}
SAFE_SCOPES = {"population", "product"}
NO_QUERY_OUTPUT_MODES = {"chat", "dashboard_spec", "measurement_spec"}


def load_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("request must be a JSON object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def canonical_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def valid_timestamp(value: Any) -> bool:
    if not nonempty(value):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() is not None


def validate_request(request: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if request.get("version") != 1:
        errors.append("version must be 1")
    for field in ("request_id", "decision", "audience", "business_question"):
        if not nonempty(request.get(field)):
            errors.append(f"{field} must be a non-empty string")

    mode = request.get("mode")
    if mode not in MODES:
        errors.append(f"mode must be one of {sorted(MODES)}")

    output_mode = request.get("output_mode")
    if output_mode not in OUTPUT_MODES:
        errors.append(f"output_mode must be one of {sorted(OUTPUT_MODES)}")

    data_required = request.get("data_required")
    if not isinstance(data_required, bool):
        errors.append("data_required must be boolean")
    elif mode in DATA_REQUIRED_MODES and not data_required:
        errors.append(f"{mode} requires data_required=true")
    elif data_required is False and output_mode not in NO_QUERY_OUTPUT_MODES:
        errors.append(
            f"no-query analysis output_mode must be one of {sorted(NO_QUERY_OUTPUT_MODES)}"
        )

    scope = request.get("analysis_scope")
    if scope not in SAFE_SCOPES:
        errors.append("analysis_scope must be population or product")

    if not nonempty(request.get("grain")):
        errors.append("grain must be a non-empty string")
    if not nonempty(request.get("timezone")):
        errors.append("timezone must be a non-empty string")

    metrics = request.get("metric_definitions")
    if not isinstance(metrics, list) or not metrics:
        errors.append("metric_definitions must be a non-empty list")
    else:
        for index, metric in enumerate(metrics):
            if not isinstance(metric, dict):
                errors.append(f"metric_definitions[{index}] must be an object")
                continue
            for field in ("name", "formula", "grain"):
                if not nonempty(metric.get(field)):
                    errors.append(f"metric_definitions[{index}].{field} must be non-empty")

    blocking = request.get("blocking_open_questions")
    if not isinstance(blocking, list):
        errors.append("blocking_open_questions must be a list")
    else:
        for index, question in enumerate(blocking):
            if not isinstance(question, dict):
                errors.append(f"blocking_open_questions[{index}] must be an object")
                continue
            if not nonempty(question.get("id")) or not nonempty(question.get("question")):
                errors.append(f"blocking_open_questions[{index}] needs id and question")
            if question.get("resolved") is not True:
                errors.append(f"blocking_open_questions[{index}] is unresolved")
            else:
                resolution = question.get("resolution")
                if not isinstance(resolution, dict):
                    errors.append(f"blocking_open_questions[{index}] needs resolution evidence")
                    continue
                resolver = resolution.get("principal")
                if (
                    not isinstance(resolver, dict)
                    or resolver.get("type") != "human"
                    or not nonempty(resolver.get("id"))
                ):
                    errors.append(
                        f"blocking_open_questions[{index}] resolution needs a human principal"
                    )
                if not nonempty(resolution.get("answer")):
                    errors.append(f"blocking_open_questions[{index}] resolution needs an answer")
                if not valid_timestamp(resolution.get("timestamp")):
                    errors.append(
                        f"blocking_open_questions[{index}] resolution needs RFC 3339 timestamp"
                    )

    if data_required:
        period = request.get("time_range")
        if not isinstance(period, dict):
            errors.append("time_range must be an object for data-backed analysis")
        elif not nonempty(period.get("start")) or not nonempty(period.get("end")):
            errors.append("time_range.start and time_range.end must be non-empty")

    request_hash = canonical_hash(request)
    status = "PASS" if not errors else "BLOCKED"
    if errors and any("blocking_open_questions" in error for error in errors):
        readiness = "NEEDS_CLARIFICATION"
    elif errors:
        readiness = "BLOCKED"
    elif data_required:
        readiness = "READY_FOR_SOURCING"
    else:
        readiness = "READY_FOR_MEASUREMENT_DESIGN"
    return {
        "status": status,
        "readiness": readiness,
        "business_request_hash": request_hash,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request")
    args = parser.parse_args()
    try:
        report = validate_request(load_json(args.request))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        report = {
            "status": "BLOCKED",
            "readiness": "BLOCKED",
            "business_request_hash": None,
            "errors": [str(exc)],
            "warnings": [],
        }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
