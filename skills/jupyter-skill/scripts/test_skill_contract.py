#!/usr/bin/env python3
"""Check portable Jupyter skill invariants that are easy to regress."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"


def main() -> int:
    text = SKILL.read_text(encoding="utf-8")
    checks = {
        "name": "name: jupyter-skill" in text,
        "license": "license: MIT" in text,
        "pii query deny": "Do not query PII." in text,
        "unknown classification deny": "Treat an unclassified field as PII." in text,
        "no inferred classification": "Never infer `non_pii`" in text,
        "individual scope deny": "Block individual-scoped analysis." in text,
        "no upstream PII workaround": "moving the person-level filter into an upstream view" in text,
        "oversized CSV deny": "a CSV file cannot be created" in text,
        "no partial fallback": "Do not create a partial file." in text,
        "query plan validator": "scripts/validate_query_plan.py" in text,
        "result validator": "scripts/validate_result.py" in text,
        "delivery manifest": "scripts/build_delivery_manifest.py" in text,
        "line budget": len(text.splitlines()) <= 250,
        "no private IPv4": not re.search(r"\b10(?:\.\d{1,3}){3}\b", text),
        "no private organisation marker": "zalopay" not in text.lower(),
        "no proprietary tool name": "mcp__" not in text,
    }

    for link in re.findall(r"\]\(([^)]+\.md)\)", text):
        checks[f"link {link}"] = (ROOT / link).is_file()

    failures = [name for name, passed in checks.items() if not passed]
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
    if failures:
        print(f"\nContract failed: {len(failures)} check(s)", file=sys.stderr)
        return 1
    print(f"\nContract passed: {len(checks)} checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
