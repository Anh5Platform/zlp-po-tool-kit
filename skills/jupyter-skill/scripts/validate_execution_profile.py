#!/usr/bin/env python3
"""Validate a non-secret execution profile for the portable Jupyter workflow."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REQUIRED_STRINGS = {
    "profile_name",
    "kernel_kind",
    "source_kind",
    "read_only_proof",
    "classification_source",
    "cleanup_policy",
    "artifact_delivery",
}
REQUIRED_POSITIVE_INTEGERS = {
    "max_query_seconds",
    "max_export_rows",
    "max_export_bytes",
}
PROHIBITED_KEY = re.compile(
    r"(?i)(api[_-]?key|credential|password|private[_-]?key|secret|token|url|endpoint|host)"
)
PRIVATE_IPV4 = re.compile(
    r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"
)


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def validate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    for key in sorted(profile):
        if PROHIBITED_KEY.search(str(key)):
            findings.append(
                {
                    "severity": "BLOCKED",
                    "code": "PRIVATE_CONFIGURATION_KEY",
                    "message": f"profile key '{key}' may contain private configuration or a credential",
                }
            )
    rendered = json.dumps(profile, ensure_ascii=False)
    if PRIVATE_IPV4.search(rendered):
        findings.append(
            {
                "severity": "BLOCKED",
                "code": "PRIVATE_NETWORK_VALUE",
                "message": "profile contains a private network address",
            }
        )

    for key in sorted(REQUIRED_STRINGS):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            findings.append(
                {
                    "severity": "ERROR",
                    "code": "PROFILE_FIELD_MISSING",
                    "message": f"{key} must be a non-empty string",
                }
            )
    for key in sorted(REQUIRED_POSITIVE_INTEGERS):
        value = profile.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            findings.append(
                {
                    "severity": "ERROR",
                    "code": "PROFILE_LIMIT_INVALID",
                    "message": f"{key} must be a positive integer",
                }
            )

    severities = {item["severity"] for item in findings}
    if "BLOCKED" in severities:
        status = "BLOCKED"
    elif "ERROR" in severities:
        status = "FAIL"
    else:
        status = "PASS"
    return {"status": status, "profile_allowed": status == "PASS", "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_profile(load_json(args.profile))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
