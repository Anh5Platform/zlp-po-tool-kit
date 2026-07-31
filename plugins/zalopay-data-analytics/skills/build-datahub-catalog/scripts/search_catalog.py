#!/usr/bin/env python3
"""Search catalog v2 with deterministic, authority-aware ranking explanations."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from catalog_io import (
    CatalogError,
    RFC3339_RE,
    canonical_hash,
    iter_record_files,
    load_document,
    review_status,
)
from validate_profile import validate_profile


def tokens(value: str) -> set[str]:
    return {item for item in re.findall(r"[a-z0-9_]+", value.lower()) if len(item) > 1}


def normalise(value: str) -> str:
    return " ".join(sorted(tokens(value)))


def visible(record: dict[str, Any], include_drafts: bool) -> bool:
    status = review_status(record)
    if status in {"rejected", "deprecated"}:
        return False
    return status == "accepted" or include_drafts


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def search(
    root: Path,
    query: str,
    include_drafts: bool = False,
    as_of: datetime | None = None,
    profile: dict[str, Any] | None = None,
) -> list[dict]:
    as_of = as_of or datetime.now(timezone.utc)
    query_tokens = tokens(query)
    normalised_query = normalise(query)
    datasets: dict[str, tuple[Path, dict[str, Any]]] = {}
    technical: dict[str, list[dict[str, Any]]] = {}
    schemas: dict[str, dict[str, Any]] = {}
    domain_aliases: dict[str, list[str]] = {}
    claims: dict[str, list[str]] = {}

    visible_records: list[tuple[Path, dict[str, Any]]] = []
    for path in iter_record_files(root):
        record = load_document(path)
        if isinstance(record, dict) and visible(record, include_drafts):
            visible_records.append((path, record))
    evidence = {
        str(record.get("evidence_id", "")): record
        for _, record in visible_records
        if record.get("kind") == "Evidence"
    }
    schema_records = {
        str(record.get("snapshot_id", "")): record
        for _, record in visible_records
        if record.get("kind") == "SchemaSnapshot"
    }

    def refs_are_fresh(
        record: dict[str, Any], fact: str, expected_fingerprint: str
    ) -> bool:
        refs = [evidence.get(str(item)) for item in record.get("evidence_ids", [])]
        return bool(refs) and all(
            item
            and fact in set(map(str, item.get("authority_scope", [])))
            and item.get("observation_scope", {})
            .get("fact_fingerprints", {})
            .get(fact)
            == expected_fingerprint
            and (
                profile is None
                or item.get("evidence_kind")
                in profile.get("authority_by_fact", {}).get(fact, [])
            )
            and (
                parse_time(str(item.get("observed_at"))) <= as_of
            )
            and (
                not item.get("fresh_until")
                or parse_time(str(item["fresh_until"])) >= as_of
            )
            for item in refs
        )

    for path, record in visible_records:
        kind = record.get("kind")
        if kind == "Dataset":
            if refs_are_fresh(
                record,
                "canonical_identity",
                canonical_hash(record.get("dataset_id")),
            ):
                datasets[str(record.get("dataset_id", ""))] = (path, record)
        elif kind == "TechnicalMetadataSnapshot":
            pinned_schema = schema_records.get(
                str(record.get("schema_snapshot_id", ""))
            )
            if (
                refs_are_fresh(
                    record,
                    "path",
                    canonical_hash(
                        {
                            "dataset_id": record.get("dataset_id"),
                            "locations": record.get("locations", []),
                        }
                    ),
                )
                and refs_are_fresh(
                    record,
                    "lifecycle_status",
                    canonical_hash(
                        {
                            "dataset_id": record.get("dataset_id"),
                            "lifecycle_status": record.get("lifecycle_status"),
                        }
                    ),
                )
                and pinned_schema
                and refs_are_fresh(
                    pinned_schema,
                    "schema",
                    canonical_hash(
                        {
                            "dataset_id": pinned_schema.get("dataset_id"),
                            "schema_fingerprint": pinned_schema.get("fingerprint"),
                        }
                    ),
                )
                and parse_time(str(record.get("observed_at"))) <= as_of
                and parse_time(str(pinned_schema.get("observed_at"))) <= as_of
                and (
                    not record.get("valid_from")
                    or parse_time(str(record.get("valid_from"))) <= as_of
                )
                and (
                    not record.get("valid_to")
                    or parse_time(str(record.get("valid_to"))) >= as_of
                )
            ):
                technical.setdefault(str(record.get("dataset_id", "")), []).append(
                    record
                )
        elif kind == "SchemaSnapshot":
            schemas[str(record.get("snapshot_id", ""))] = record
        elif kind == "DomainPack":
            domain = str(record.get("domain_id", ""))
            for item in record.get("dataset_refs", []):
                dataset_id = str(item.get("dataset_id", ""))
                domain_aliases.setdefault(dataset_id, []).extend(
                    f"{domain}::{alias}" for alias in item.get("aliases", [])
                )
        elif kind == "SemanticClaim":
            authority_fact = str(record.get("authority_fact", ""))
            claim_fingerprint = canonical_hash(
                {
                    "subject_id": record.get("subject_id"),
                    "authority_fact": record.get("authority_fact"),
                    "predicate": record.get("predicate"),
                    "value": record.get("value"),
                    "valid_from": record.get("valid_from"),
                    "valid_to": record.get("valid_to"),
                }
            )
            if authority_fact and refs_are_fresh(
                record, authority_fact, claim_fingerprint
            ):
                claims.setdefault(str(record.get("subject_id", "")), []).append(
                    f"{record.get('predicate', '')} {record.get('value', '')}"
                )

    results: list[dict[str, Any]] = []
    for dataset_id, (path, dataset) in datasets.items():
        active_snapshots = [
            item
            for item in technical.get(dataset_id, [])
            if item.get("lifecycle_status") == "Active"
        ]
        if not active_snapshots:
            continue
        latest_observed = max(
            parse_time(str(item.get("observed_at"))) for item in active_snapshots
        )
        latest_snapshots = [
            item
            for item in active_snapshots
            if parse_time(str(item.get("observed_at"))) == latest_observed
        ]
        current = min(
            latest_snapshots, key=lambda item: str(item.get("technical_snapshot_id", ""))
        )
        technical_ambiguity = len(latest_snapshots) > 1
        locations = [
            str(item.get("uri", ""))
            for item in current.get("locations", [])
            if isinstance(item, dict)
        ]
        aliases = sorted(domain_aliases.get(dataset_id, []))
        qualified_name = str(dataset.get("qualified_name", ""))
        schema = schemas.get(str(current.get("schema_snapshot_id", "")), {})
        fields = sorted(
            str(item.get("name", ""))
            for item in schema.get("fields", [])
            if isinstance(item, dict) and item.get("name")
        )
        claim_text = " ".join(claims.get(dataset_id, []))

        breakdown: list[dict[str, Any]] = []
        if query == dataset_id or query in locations:
            breakdown.append({"tier": 1, "match": "exact_urn_or_path"})
        if any(query_tokens and query_tokens.issubset(tokens(location)) for location in locations):
            breakdown.append({"tier": 2, "match": "active_authoritative_path"})
        if normalised_query and (
            normalised_query == normalise(qualified_name)
            or any(normalised_query == normalise(alias) for alias in aliases)
        ):
            breakdown.append({"tier": 3, "match": "exact_qualified_name_or_scoped_alias"})
        matched_fields = sorted(
            field for field in fields if query_tokens & tokens(field)
        )
        if matched_fields:
            breakdown.append(
                {"tier": 4, "match": "field_on_pinned_schema", "fields": matched_fields}
            )
        semantic_terms = sorted(query_tokens & tokens(claim_text))
        if semantic_terms:
            breakdown.append(
                {"tier": 5, "match": "accepted_semantic_claim", "terms": semantic_terms}
            )
        general_terms = sorted(
            query_tokens
            & tokens(" ".join([dataset_id, qualified_name, *aliases, *locations]))
        )
        if general_terms and not breakdown:
            breakdown.append(
                {"tier": 6, "match": "partial_technical_metadata", "terms": general_terms}
            )
        if not breakdown:
            continue
        tier = min(int(item["tier"]) for item in breakdown)
        results.append(
            {
                "dataset_id": dataset_id,
                "technical_snapshot_id": current.get("technical_snapshot_id"),
                "schema_snapshot_id": current.get("schema_snapshot_id"),
                "review_status": review_status(dataset),
                "lifecycle_status": current.get("lifecycle_status"),
                "rank_tier": tier,
                "match_breakdown": sorted(
                    breakdown, key=lambda item: (item["tier"], item["match"])
                ),
                "aliases": aliases,
                "record_path": path.relative_to(root).as_posix(),
                "ambiguous": technical_ambiguity,
            }
        )

    results.sort(key=lambda item: (item["rank_tier"], item["dataset_id"]))
    if results:
        best_tier = results[0]["rank_tier"]
        tied = [item for item in results if item["rank_tier"] == best_tier]
        if len(tied) > 1:
            for item in tied:
                item["ambiguous"] = True
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog_root", type=Path)
    parser.add_argument("query")
    parser.add_argument("--include-drafts", action="store_true")
    parser.add_argument("--as-of", required=True, help="RFC3339 search instant")
    parser.add_argument("--standards-profile", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    if args.as_of and not RFC3339_RE.fullmatch(args.as_of):
        print("ERROR: --as-of must be RFC3339", file=sys.stderr)
        return 2
    as_of = parse_time(args.as_of)
    try:
        profile = load_document(args.standards_profile)
    except (CatalogError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not isinstance(profile, dict):
        print("ERROR: standards profile must be an object", file=sys.stderr)
        return 2
    profile_errors = validate_profile(profile)
    if profile_errors:
        for error in profile_errors:
            print(f"ERROR: profile: {error}", file=sys.stderr)
        return 2
    results = search(
        args.catalog_root.resolve(),
        args.query,
        args.include_drafts,
        as_of,
        profile,
    )
    print(json.dumps(results[: max(args.limit, 0)], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
