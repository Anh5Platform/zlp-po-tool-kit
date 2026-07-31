#!/usr/bin/env python3
"""Validate and fingerprint a ZaloPay analytics request."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


MODES = {"diagnose_metric", "design_measurement", "build_readout"}
DATA_REQUIRED_MODES = {"diagnose_metric", "build_readout"}
OUTPUT_MODES = {"chat", "csv", "html"}
SAFE_SCOPES = {"population", "product"}


def load_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("request must be a JSON object")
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
    if request.get("version") != 2:
        errors.append("version must be 2")
    for field in ("request_id", "decision", "audience", "business_question", "grain", "timezone"):
        if not nonempty(request.get(field)):
            errors.append(f"{field} must be a non-empty string")

    mode = request.get("mode")
    if mode not in MODES:
        errors.append(f"mode must be one of {sorted(MODES)}")
    data_required = request.get("data_required")
    if not isinstance(data_required, bool):
        errors.append("data_required must be boolean")
    elif mode in DATA_REQUIRED_MODES and not data_required:
        errors.append(f"{mode} requires data_required=true")

    if request.get("analysis_scope") not in SAFE_SCOPES:
        errors.append("analysis_scope must be population or product")

    delivery = request.get("delivery_request")
    if not isinstance(delivery, dict):
        errors.append("delivery_request must be an object")
        delivery = {}
    delivery_mode = delivery.get("mode")
    if delivery_mode not in OUTPUT_MODES:
        errors.append(f"delivery_request.mode must be one of {sorted(OUTPUT_MODES)}")
    explicit = delivery.get("explicit")
    if not isinstance(explicit, bool):
        errors.append("delivery_request.explicit must be boolean")
    elif delivery_mode in {"csv", "html"} and explicit is not True:
        errors.append(f"{delivery_mode} delivery requires explicit=true")
    elif delivery_mode == "chat" and explicit is not False:
        errors.append("chat is the default and must use explicit=false")
    if data_required is False and delivery_mode != "chat":
        errors.append("no-query measurement design is delivered in chat")

    local = request.get("local_materialization_requested")
    if not isinstance(local, bool):
        errors.append("local_materialization_requested must be boolean")
    elif delivery_mode in {"csv", "html"} and not local:
        errors.append(f"{delivery_mode} requires local_materialization_requested=true")

    sample = request.get("sample_request")
    if sample is not None:
        if not isinstance(sample, dict):
            errors.append("sample_request must be null or an object")
        else:
            if sample.get("needed") is not True:
                errors.append("sample_request.needed must be true")
            if not nonempty(sample.get("reason")):
                errors.append("sample_request.reason is required")
            if not positive_int(sample.get("max_rows"), 100):
                errors.append("sample_request.max_rows must be an integer from 1 to 100")

    surfaces = request.get("surface_scope")
    if surfaces is not None and (
        not isinstance(surfaces, list)
        or not surfaces
        or not all(nonempty(item) for item in surfaces)
        or len(surfaces) != len(set(surfaces))
    ):
        errors.append("surface_scope must be null or a non-empty unique string list")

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
            if question.get("resolved") is not True:
                errors.append(f"blocking_open_questions[{index}] is unresolved")
                continue
            resolution = question.get("resolution")
            if not isinstance(resolution, dict):
                errors.append(f"blocking_open_questions[{index}] needs resolution evidence")
            elif (
                resolution.get("principal", {}).get("type") != "human"
                or not nonempty(resolution.get("principal", {}).get("id"))
                or not nonempty(resolution.get("answer"))
                or not valid_timestamp(resolution.get("timestamp"))
            ):
                errors.append(f"blocking_open_questions[{index}] resolution is invalid")

    if data_required:
        period = request.get("time_range")
        if not isinstance(period, dict) or not nonempty(period.get("start")) or not nonempty(
            period.get("end")
        ):
            errors.append("data-backed analysis requires time_range.start and time_range.end")

    request_hash = canonical_hash(request)
    if errors and any("blocking_open_questions" in item for item in errors):
        readiness = "NEEDS_CLARIFICATION"
    elif errors:
        readiness = "BLOCKED"
    elif data_required:
        readiness = "READY_FOR_SOURCING"
    else:
        readiness = "READY_FOR_MEASUREMENT_DESIGN"
    return {
        "status": "PASS" if not errors else "BLOCKED",
        "readiness": readiness,
        "business_request_hash": request_hash,
        "errors": errors,
        "warnings": [],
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
