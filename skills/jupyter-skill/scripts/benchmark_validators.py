#!/usr/bin/env python3
"""Benchmark deterministic Jupyter skill validators without querying data."""

from __future__ import annotations

import argparse
import json
import time

from validate_query_plan import validate_plan
from validate_result import validate_result


def fixtures() -> tuple[dict, dict, dict, dict]:
    profile = {
        "profile_name": "approved-remote-python",
        "kernel_kind": "remote_python",
        "source_kind": "sql_warehouse",
        "read_only_proof": "The approved runtime identity has read-only source access.",
        "classification_source": "Approved data catalogue",
        "max_query_seconds": 300,
        "max_export_rows": 100000,
        "max_export_bytes": 26214400,
        "cleanup_policy": "retain_shared",
        "artifact_delivery": "Approved local output directory",
    }
    plan = {
        "business_question": "How did approved events change by week?",
        "decision_supported": "Decide whether deeper investigation is needed.",
        "source": "approved_product_events",
        "time_range": {"from": "2026-01-01", "to": "2026-01-31"},
        "grain": "week",
        "timezone": "UTC",
        "profile_name": "approved-remote-python",
        "analysis_scope": "population",
        "pii_policy": "deny",
        "columns": [
            {
                "name": "event_week",
                "classification": "non_pii",
                "classification_source": "approved catalogue",
                "uses": ["select", "group_by", "output"],
            },
            {
                "name": "event_count",
                "classification": "non_pii",
                "classification_source": "derived aggregate",
                "uses": ["select", "output"],
            },
        ],
        "filters": [],
        "joins": [],
        "expected_output_rows": 5,
        "max_export_rows": 100000,
        "max_export_bytes": 26214400,
        "output_format": "csv",
    }
    summary = {
        "row_count": 5,
        "estimated_csv_bytes": 2048,
        "columns": [
            {
                "name": "event_week",
                "classification": "non_pii",
                "classification_source": "approved catalogue",
            },
            {
                "name": "event_count",
                "classification": "non_pii",
                "classification_source": "derived aggregate",
            },
        ],
        "null_counts": {"event_week": 0},
        "duplicate_key_count": 0,
        "domain_violation_counts": {},
        "reconciliation": {"status": "pass", "delta": 0},
        "freshness": {"status": "pass"},
        "is_truncated": False,
    }
    expectations = {
        "max_export_rows": 100000,
        "max_export_bytes": 26214400,
        "required_columns": ["event_week", "event_count"],
        "non_null_columns": ["event_week"],
        "require_unique_key": True,
    }
    return profile, plan, summary, expectations


def benchmark(iterations: int) -> dict:
    profile, plan, summary, expectations = fixtures()
    started = time.perf_counter()
    for _ in range(iterations):
        if validate_plan(plan, profile)["status"] != "PASS":
            raise RuntimeError("query-plan benchmark fixture failed validation")
    plan_seconds = time.perf_counter() - started

    started = time.perf_counter()
    for _ in range(iterations):
        if validate_result(summary, expectations, profile)["status"] != "PASS":
            raise RuntimeError("result benchmark fixture failed validation")
    result_seconds = time.perf_counter() - started
    return {
        "iterations": iterations,
        "query_plan": {
            "seconds": round(plan_seconds, 6),
            "validations_per_second": round(iterations / plan_seconds, 2),
        },
        "result": {
            "seconds": round(result_seconds, 6),
            "validations_per_second": round(iterations / result_seconds, 2),
        },
        "scope": "local deterministic validators only; no data query",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=10000)
    args = parser.parse_args()
    if args.iterations <= 0:
        parser.error("--iterations must be greater than zero")
    print(json.dumps(benchmark(args.iterations), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
