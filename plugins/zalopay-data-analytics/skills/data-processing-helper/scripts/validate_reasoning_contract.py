#!/usr/bin/env python3
"""Validate the domain-neutral data-processing-helper handoff."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ALLOWED_KEYS = {
    "contract_version",
    "metric_contract",
    "mece_tree",
    "formulas",
    "validation_plan",
    "interpretation",
    "facts",
    "assumptions",
    "open_questions",
}
FORBIDDEN_KEY_TOKENS = {
    "dataset_id",
    "dataset_urn",
    "event_id",
    "hdfs_path",
    "mcp",
    "jupyter",
    "query_result",
    "sql",
    "spark",
}
FORBIDDEN_VALUE_PATTERNS = (
    re.compile(r"\bhdfs://", re.I),
    re.compile(r"https?://10\.", re.I),
    re.compile(r"\b(?:execute_code|use_notebook|list_files)\b", re.I),
)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("reasoning contract must be a JSON object")
    return value


def walk(value: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")
            if normalized in FORBIDDEN_KEY_TOKENS:
                errors.append(f"{path}.{key} is outside helper ownership")
            errors.extend(walk(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(walk(child, f"{path}[{index}]"))
    elif isinstance(value, str):
        for pattern in FORBIDDEN_VALUE_PATTERNS:
            if pattern.search(value):
                errors.append(f"{path} contains connector or private-path content")
                break
    return errors


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_contract(contract: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    extra = sorted(set(contract) - ALLOWED_KEYS)
    if extra:
        errors.append("unsupported top-level outputs: " + ", ".join(extra))
    if contract.get("contract_version") != 1:
        errors.append("contract_version must be 1")

    metrics = contract.get("metric_contract")
    if not isinstance(metrics, list) or not metrics:
        errors.append("metric_contract must be a non-empty list")
        metrics = []
    metric_ids: set[str] = set()
    for index, metric in enumerate(metrics):
        if not isinstance(metric, dict):
            errors.append(f"metric_contract[{index}] must be an object")
            continue
        for field in ("id", "name", "formula_id", "grain", "status"):
            if not nonempty(metric.get(field)):
                errors.append(f"metric_contract[{index}].{field} must be non-empty")
        if nonempty(metric.get("id")):
            metric_ids.add(metric["id"])
        if metric.get("status") not in {"CONFIRMED", "NEEDS_CONFIRMATION"}:
            errors.append(f"metric_contract[{index}].status is invalid")

    tree = contract.get("mece_tree")
    if not isinstance(tree, dict) or not isinstance(tree.get("branches"), list):
        errors.append("mece_tree.branches must be a list")

    formulas = contract.get("formulas")
    if not isinstance(formulas, list) or not formulas:
        errors.append("formulas must be a non-empty list")
    else:
        for index, formula in enumerate(formulas):
            if not isinstance(formula, dict):
                errors.append(f"formulas[{index}] must be an object")
                continue
            if formula.get("metric_id") not in metric_ids:
                errors.append(f"formulas[{index}] must bind a metric_contract id")
            for field in ("id", "expression", "input_grain", "output_grain"):
                if not nonempty(formula.get(field)):
                    errors.append(f"formulas[{index}].{field} must be non-empty")

    plan = contract.get("validation_plan")
    if not isinstance(plan, list) or not plan:
        errors.append("validation_plan must be a non-empty list")

    interpretation = contract.get("interpretation")
    if interpretation is not None:
        if not isinstance(interpretation, dict):
            errors.append("interpretation must be null or an object")
        elif interpretation.get("validation_status") not in {"PASS", "WARNING_APPROVED"}:
            errors.append("interpretation requires validated result status")

    for key in ("facts", "assumptions", "open_questions"):
        if not isinstance(contract.get(key), list):
            errors.append(f"{key} must be a list")
    errors.extend(walk(contract))
    return {"status": "PASS" if not errors else "BLOCKED", "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    try:
        report = validate_contract(load_json(args.contract))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        report = {"status": "BLOCKED", "errors": [str(exc)]}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
