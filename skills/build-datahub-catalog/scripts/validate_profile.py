#!/usr/bin/env python3
"""Validate an external standards profile without exposing organisational values."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from catalog_io import CatalogError, load_document, secret_findings

FACTS = {
    "canonical_identity",
    "path",
    "schema",
    "lifecycle_status",
    "business_meaning",
    "use_case",
    "owner",
    "documentation",
    "value_domain",
    "join_validation",
}
QUERY_FACTS = {"value_domain", "join_validation"}


def validate_profile(profile: dict) -> list[str]:
    errors: list[str] = []
    if profile.get("profile_version") != 1:
        errors.append("profile_version must be 1")
    authority = profile.get("authority_by_fact")
    if not isinstance(authority, dict):
        return errors + ["authority_by_fact must be an object"]
    missing = FACTS - set(authority)
    if missing:
        errors.append(f"authority_by_fact is missing {sorted(missing)!r}")
    for fact, sources in authority.items():
        if fact not in FACTS:
            errors.append(f"unknown authority fact {fact!r}")
        if not isinstance(sources, list) or not sources:
            errors.append(f"authority source list for {fact!r} must be non-empty")
        if "bounded_query" in (sources or []) and fact not in QUERY_FACTS:
            errors.append(f"bounded_query cannot authoritatively define {fact!r}")

    confluence = profile.get("confluence_enrichment")
    if not isinstance(confluence, dict):
        errors.append("confluence_enrichment must be an object")
    else:
        if confluence.get("mode") != "conditional":
            errors.append("confluence_enrichment.mode must be conditional")
        triggers = confluence.get("triggers")
        if not isinstance(triggers, list) or not triggers:
            errors.append("confluence_enrichment.triggers must be non-empty")

    query = profile.get("bounded_query")
    if not isinstance(query, dict):
        errors.append("bounded_query must be an object")
    else:
        checks = query.get("allowed_checks")
        if not isinstance(checks, list) or not checks:
            errors.append("bounded_query.allowed_checks must be non-empty")
        elif set(checks) - {"value_domain", "join_validation"}:
            errors.append("bounded_query contains unsupported checks")
        if query.get("aggregate_only") is not True:
            errors.append("bounded_query.aggregate_only must be true")
        if query.get("row_samples_allowed") is not False:
            errors.append("bounded_query.row_samples_allowed must be false")
        if not isinstance(query.get("max_partitions"), int) or query.get(
            "max_partitions", 0
        ) <= 0:
            errors.append("bounded_query.max_partitions must be a positive integer")

    privacy = profile.get("privacy")
    if not isinstance(privacy, dict):
        errors.append("privacy must be an object")
    else:
        classifications = privacy.get("classifications")
        if not isinstance(classifications, list) or not classifications:
            errors.append("privacy.classifications must be non-empty")
            classifications = []
        rules = privacy.get("rules")
        if not isinstance(rules, list) or not rules:
            errors.append("privacy.rules must be non-empty")
            rules = []
        covered = set()
        for index, rule in enumerate(rules):
            if not isinstance(rule, dict):
                errors.append(f"privacy.rules[{index}] must be an object")
                continue
            classification = rule.get("classification")
            if classification not in classifications:
                errors.append(
                    f"privacy.rules[{index}] uses unknown classification"
                )
            else:
                covered.add(classification)
            for field in (
                "purposes",
                "allowed_handling",
                "export_policy",
                "minimization",
            ):
                if not isinstance(rule.get(field), list) or not rule.get(field):
                    errors.append(f"privacy.rules[{index}].{field} must be non-empty")
        missing_rules = set(classifications) - covered
        if missing_rules:
            errors.append(
                f"privacy classifications lack rules: {sorted(missing_rules)!r}"
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("standards_profile", type=Path)
    args = parser.parse_args()
    try:
        profile = load_document(args.standards_profile)
    except (CatalogError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not isinstance(profile, dict):
        print("ERROR: standards profile must be an object", file=sys.stderr)
        return 2
    errors = validate_profile(profile)
    errors.extend(
        f"possible {finding}; private values do not belong in a public profile"
        for finding in secret_findings(args.standards_profile)
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Standards profile validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
