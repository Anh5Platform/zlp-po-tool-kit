#!/usr/bin/env python3
"""Validate catalog v2 ontology, lineage, authority, review, and safety gates."""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from catalog_io import (
    CatalogError,
    RFC3339_RE,
    URN_RE,
    canonical_hash,
    expected_evidence_id,
    iter_proposal_files,
    iter_record_files,
    load_document,
    review_status,
    secret_findings,
    split_field_ref,
    transition_allowed,
    valid_review,
    without_review,
)
from generate_index import build_index
from authority_policy import resolve_fact
from validate_profile import validate_profile

KINDS = {
    "Dataset": "dataset_id",
    "TechnicalMetadataSnapshot": "technical_snapshot_id",
    "SchemaSnapshot": "snapshot_id",
    "SemanticClaim": "claim_id",
    "Relationship": "relationship_id",
    "Evidence": "evidence_id",
    "DomainPack": "domain_id",
}

AUTHORITY_SCOPES = {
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
LIFECYCLE_STATUSES = {"Draft", "Active", "Inactive", "Deprecated"}
CARDINALITIES = {
    "one_to_one",
    "one_to_many",
    "many_to_one",
    "many_to_many",
    "unknown",
}
IMMUTABLE_KINDS = {"TechnicalMetadataSnapshot", "SchemaSnapshot", "Evidence"}


def load_records(root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Path], list[str]]:
    records: dict[str, dict[str, Any]] = {}
    paths: dict[str, Path] = {}
    errors: list[str] = []
    for path in iter_record_files(root):
        try:
            record = load_document(path)
        except (CatalogError, OSError) as exc:
            errors.append(str(exc))
            continue
        if not isinstance(record, dict):
            errors.append(f"{path}: record must be an object")
            continue
        kind = str(record.get("kind", ""))
        id_field = KINDS.get(kind)
        if not id_field:
            errors.append(f"{path}: unsupported kind {kind!r}")
            continue
        record_id = record.get(id_field)
        if not isinstance(record_id, str) or not record_id:
            errors.append(f"{path}: missing {id_field}")
            continue
        key = f"{kind}:{record_id}"
        if key in records:
            errors.append(f"{path}: duplicate {kind} ID {record_id!r}")
            continue
        records[key] = record
        paths[key] = path
    return records, paths, errors


def field_names(snapshot: dict[str, Any]) -> set[str]:
    return {
        str(field.get("name"))
        for field in snapshot.get("fields", [])
        if isinstance(field, dict) and field.get("name")
    }


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _evidence_scopes(record: dict[str, Any]) -> set[str]:
    scopes = record.get("authority_scope", [])
    return {str(item) for item in scopes} if isinstance(scopes, list) else set()


def _evidence_refs(record: dict[str, Any]) -> list[str]:
    refs = record.get("evidence_ids", [])
    return [str(item) for item in refs] if isinstance(refs, list) else []


def validate(
    root: Path,
    baseline: Path | None,
    as_of: datetime | None = None,
    profile: dict[str, Any] | None = None,
) -> list[str]:
    records, paths, errors = load_records(root)
    datasets = {
        key.split(":", 1)[1]: value
        for key, value in records.items()
        if key.startswith("Dataset:")
    }
    technical = {
        key.split(":", 1)[1]: value
        for key, value in records.items()
        if key.startswith("TechnicalMetadataSnapshot:")
    }
    snapshots = {
        key.split(":", 1)[1]: value
        for key, value in records.items()
        if key.startswith("SchemaSnapshot:")
    }
    claims = {
        key.split(":", 1)[1]: value
        for key, value in records.items()
        if key.startswith("SemanticClaim:")
    }
    evidence = {
        key.split(":", 1)[1]: value
        for key, value in records.items()
        if key.startswith("Evidence:")
    }
    aliases: dict[str, str] = {}
    claim_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    source_keys: dict[str, str] = {}

    def validate_authority_refs(
        record: dict[str, Any],
        evidence_ids: list[str],
        fact: str,
        path: Path,
        expected_fingerprint: str,
    ) -> None:
        if not evidence_ids:
            errors.append(f"{path}: {record.get('kind')} requires evidence for {fact}")
            return
        assertions = []
        for evidence_id in evidence_ids:
            item = evidence.get(evidence_id)
            if not item:
                errors.append(f"{path}: unknown evidence_id {evidence_id!r}")
                continue
            if review_status(record) == "accepted" and review_status(item) != "accepted":
                errors.append(
                    f"{path}: accepted record references unaccepted evidence "
                    f"{evidence_id!r}"
                )
            if fact not in _evidence_scopes(item):
                errors.append(
                    f"{path}: evidence {evidence_id!r} lacks {fact!r} authority"
                )
                continue
            fingerprints = item.get("observation_scope", {}).get(
                "fact_fingerprints", {}
            )
            fingerprint = (
                fingerprints.get(fact) if isinstance(fingerprints, dict) else None
            )
            if not fingerprint:
                errors.append(
                    f"{path}: evidence {evidence_id!r} lacks a {fact!r} "
                    "value fingerprint"
                )
                continue
            if fingerprint != expected_fingerprint:
                errors.append(
                    f"{path}: evidence {evidence_id!r} {fact!r} fingerprint "
                    "does not match the governed record value"
                )
            assertions.append(
                {
                    "source_kind": item.get("evidence_kind"),
                    "evidence_id": evidence_id,
                    "value_fingerprint": fingerprint,
                }
            )
        if profile and assertions:
            resolution = resolve_fact(profile, fact, assertions)
            if resolution["status"] == "CONFLICT":
                errors.append(f"{path}: unresolved authority conflict for {fact!r}")

    for key, record in records.items():
        path = paths[key]
        if record.get("catalog_version") != 2:
            errors.append(f"{path}: catalog_version must be 2")
        for issue in valid_review(record):
            errors.append(f"{path}: {issue}")

        kind = str(record["kind"])
        if kind == "Dataset":
            dataset_id = str(record["dataset_id"])
            provisional = record.get("provisional") is True
            if provisional:
                if not dataset_id.startswith("provisional:"):
                    errors.append(f"{path}: provisional Dataset ID must start with provisional:")
                if review_status(record) != "draft":
                    errors.append(f"{path}: provisional Dataset must remain draft")
            elif not URN_RE.fullmatch(dataset_id):
                errors.append(f"{path}: dataset_id must be a complete DataHub URN")
            for field in ("platform", "environment", "qualified_name"):
                if not record.get(field):
                    errors.append(f"{path}: Dataset requires {field}")
            if "locations" in record or "lifecycle_status" in record:
                errors.append(
                    f"{path}: mutable technical facts belong in TechnicalMetadataSnapshot"
                )
            validate_authority_refs(
                record,
                _evidence_refs(record),
                "canonical_identity",
                path,
                canonical_hash(record["dataset_id"]),
            )

        elif kind == "Evidence":
            for field in (
                "evidence_kind",
                "source_identity",
                "source_revision",
                "locator",
                "limitations",
            ):
                if not record.get(field):
                    errors.append(f"{path}: Evidence requires {field}")
            if not RFC3339_RE.fullmatch(str(record.get("observed_at", ""))):
                errors.append(f"{path}: Evidence requires RFC3339 observed_at")
            elif as_of and parse_time(str(record.get("observed_at"))) > as_of:
                errors.append(f"{path}: evidence was observed after as_of")
            content_hash = str(record.get("content_hash", ""))
            if not content_hash.startswith("sha256:") or len(content_hash) != 71:
                errors.append(f"{path}: Evidence requires a SHA-256 content_hash")
            scopes = record.get("authority_scope")
            if not isinstance(scopes, list) or not scopes:
                errors.append(f"{path}: Evidence requires non-empty authority_scope")
            else:
                unknown = set(map(str, scopes)) - AUTHORITY_SCOPES
                if unknown:
                    errors.append(f"{path}: unknown authority_scope {sorted(unknown)!r}")
                if profile:
                    authority = profile.get("authority_by_fact", {})
                    source_kind = str(record.get("evidence_kind", ""))
                    for scope in map(str, scopes):
                        allowed_sources = authority.get(scope, [])
                        if source_kind not in allowed_sources:
                            errors.append(
                                f"{path}: {source_kind!r} is not authoritative "
                                f"for {scope!r} in the standards profile"
                            )
            captured_by = record.get("captured_by")
            if not isinstance(captured_by, dict) or not all(
                captured_by.get(item) for item in ("tool", "version")
            ):
                errors.append(f"{path}: Evidence requires captured_by.tool and version")
            if not isinstance(record.get("observation_scope"), dict):
                errors.append(f"{path}: Evidence requires observation_scope object")
            if record.get("evidence_id") != expected_evidence_id(record):
                errors.append(f"{path}: evidence_id is not idempotent from source revision")
            source_key = expected_evidence_id(record)
            if source_key in source_keys:
                errors.append(
                    f"{path}: duplicate evidence source revision also used by "
                    f"{source_keys[source_key]}"
                )
            source_keys[source_key] = str(path)
            fresh_until = record.get("fresh_until")
            if fresh_until is not None:
                if not RFC3339_RE.fullmatch(str(fresh_until)):
                    errors.append(f"{path}: fresh_until must be RFC3339")
                elif as_of and parse_time(str(fresh_until)) < as_of:
                    errors.append(f"{path}: evidence is stale as of {as_of.isoformat()}")
            for ref_field in ("derived_from", "supersedes"):
                refs = record.get(ref_field, [])
                if refs is None:
                    continue
                if not isinstance(refs, list):
                    errors.append(f"{path}: {ref_field} must be a list")
                    continue
                for evidence_id in refs:
                    if evidence_id not in evidence:
                        errors.append(f"{path}: unknown {ref_field} evidence {evidence_id!r}")

        elif kind == "SchemaSnapshot":
            dataset_id = record.get("dataset_id")
            if dataset_id not in datasets:
                errors.append(f"{path}: unknown dataset_id {dataset_id!r}")
            refs = _evidence_refs(record)
            validate_authority_refs(
                record,
                refs,
                "schema",
                path,
                canonical_hash(
                    {
                        "dataset_id": record.get("dataset_id"),
                        "schema_fingerprint": record.get("fingerprint"),
                    }
                ),
            )
            if not RFC3339_RE.fullmatch(str(record.get("observed_at", ""))):
                errors.append(f"{path}: SchemaSnapshot requires RFC3339 observed_at")
            fields = record.get("fields")
            if not isinstance(fields, list):
                errors.append(f"{path}: fields must be a list")
                fields = []
            elif record.get("fingerprint") != canonical_hash(fields):
                errors.append(f"{path}: schema fingerprint does not match canonical fields")
            names = field_names(record)
            if len(names) != len(fields):
                errors.append(f"{path}: schema field names must be present and unique")
            for field in fields:
                if not isinstance(field, dict) or not all(
                    item in field for item in ("name", "native_type", "nullable")
                ):
                    errors.append(
                        f"{path}: every field requires name, native_type, and nullable"
                    )

        elif kind == "TechnicalMetadataSnapshot":
            dataset_id = record.get("dataset_id")
            schema_id = record.get("schema_snapshot_id")
            if dataset_id not in datasets:
                errors.append(f"{path}: unknown dataset_id {dataset_id!r}")
            if schema_id not in snapshots:
                errors.append(f"{path}: unknown schema_snapshot_id {schema_id!r}")
            elif snapshots[schema_id].get("dataset_id") != dataset_id:
                errors.append(f"{path}: schema snapshot belongs to another Dataset")
            lifecycle = record.get("lifecycle_status")
            if lifecycle not in LIFECYCLE_STATUSES:
                errors.append(f"{path}: invalid lifecycle_status {lifecycle!r}")
            locations = record.get("locations")
            if not isinstance(locations, list) or not locations:
                errors.append(f"{path}: TechnicalMetadataSnapshot requires locations")
                locations = []
            payload = {
                "lifecycle_status": lifecycle,
                "locations": locations,
                "properties": record.get("properties", {}),
            }
            if record.get("fingerprint") != canonical_hash(payload):
                errors.append(f"{path}: technical fingerprint does not match canonical facts")
            refs = _evidence_refs(record)
            validate_authority_refs(
                record,
                refs,
                "path",
                path,
                canonical_hash(
                    {
                        "dataset_id": dataset_id,
                        "locations": locations,
                    }
                ),
            )
            validate_authority_refs(
                record,
                refs,
                "lifecycle_status",
                path,
                canonical_hash(
                    {
                        "dataset_id": dataset_id,
                        "lifecycle_status": lifecycle,
                    }
                ),
            )
            if not RFC3339_RE.fullmatch(str(record.get("observed_at", ""))):
                errors.append(
                    f"{path}: TechnicalMetadataSnapshot requires RFC3339 observed_at"
                )
            for field in ("valid_from", "valid_to", "supersedes"):
                if field not in record:
                    errors.append(f"{path}: TechnicalMetadataSnapshot requires {field}")
            valid_from = record.get("valid_from")
            valid_to = record.get("valid_to")
            if not RFC3339_RE.fullmatch(str(valid_from or "")):
                errors.append(f"{path}: valid_from must be RFC3339")
            if valid_to is not None and not RFC3339_RE.fullmatch(str(valid_to)):
                errors.append(f"{path}: valid_to must be RFC3339 or null")
            if (
                RFC3339_RE.fullmatch(str(valid_from or ""))
                and valid_to is not None
                and RFC3339_RE.fullmatch(str(valid_to))
                and parse_time(str(valid_from)) > parse_time(str(valid_to))
            ):
                errors.append(f"{path}: valid_from must not be after valid_to")
            if not isinstance(record.get("supersedes"), list):
                errors.append(f"{path}: TechnicalMetadataSnapshot supersedes must be a list")
            else:
                for previous_id in record.get("supersedes", []):
                    previous = technical.get(str(previous_id))
                    if not previous:
                        errors.append(
                            f"{path}: unknown superseded technical snapshot "
                            f"{previous_id!r}"
                        )
                    elif previous.get("dataset_id") != dataset_id:
                        errors.append(
                            f"{path}: superseded technical snapshot belongs to "
                            "another Dataset"
                        )

        elif kind == "SemanticClaim":
            if record.get("subject_id") not in datasets:
                errors.append(f"{path}: SemanticClaim subject must reference a Dataset")
            authority_fact = record.get("authority_fact")
            if authority_fact not in {
                "business_meaning",
                "use_case",
                "owner",
                "documentation",
                "value_domain",
            }:
                errors.append(f"{path}: SemanticClaim requires valid authority_fact")
            else:
                validate_authority_refs(
                    record,
                    _evidence_refs(record),
                    str(authority_fact),
                    path,
                    canonical_hash(
                        {
                            "subject_id": record.get("subject_id"),
                            "authority_fact": record.get("authority_fact"),
                            "predicate": record.get("predicate"),
                            "value": record.get("value"),
                            "valid_from": record.get("valid_from"),
                            "valid_to": record.get("valid_to"),
                        }
                    ),
                )
            if review_status(record) not in {"rejected", "deprecated"}:
                claim_groups[
                    (str(record.get("subject_id", "")), str(record.get("predicate", "")))
                ].append(record)

        elif kind == "Relationship":
            if record.get("cardinality") not in CARDINALITIES:
                errors.append(f"{path}: invalid cardinality {record.get('cardinality')!r}")
            for side in ("left", "right"):
                field_key = f"{side}_field"
                snapshot_key = f"{side}_snapshot_id"
                parsed = split_field_ref(str(record.get(field_key, "")))
                snapshot_id = record.get(snapshot_key)
                snapshot = snapshots.get(str(snapshot_id))
                if not parsed:
                    errors.append(f"{path}: {field_key} must use <dataset-urn>#<field>")
                    continue
                dataset_id, field = parsed
                if not snapshot:
                    errors.append(f"{path}: unknown {snapshot_key} {snapshot_id!r}")
                elif snapshot.get("dataset_id") != dataset_id:
                    errors.append(f"{path}: {snapshot_key} belongs to another Dataset")
                elif field not in field_names(snapshot):
                    errors.append(f"{path}: {field_key} field {field!r} absent from pinned snapshot")
            if not isinstance(record.get("casts"), list):
                errors.append(f"{path}: Relationship requires casts list")
            if not isinstance(record.get("validation_scope"), dict):
                errors.append(f"{path}: Relationship requires validation_scope object")
            validate_authority_refs(
                record,
                _evidence_refs(record),
                "join_validation",
                path,
                canonical_hash(
                    {
                        "left_snapshot_id": record.get("left_snapshot_id"),
                        "left_field": record.get("left_field"),
                        "right_snapshot_id": record.get("right_snapshot_id"),
                        "right_field": record.get("right_field"),
                        "cardinality": record.get("cardinality"),
                        "casts": record.get("casts"),
                        "valid_from": record.get("valid_from"),
                        "valid_to": record.get("valid_to"),
                        "validation_scope": record.get("validation_scope"),
                    }
                ),
            )

        elif kind == "DomainPack":
            domain_id = str(record["domain_id"])
            for item in record.get("dataset_refs", []):
                dataset_id = item.get("dataset_id")
                if dataset_id not in datasets:
                    errors.append(f"{path}: unknown dataset reference {dataset_id!r}")
                for alias in item.get("aliases", []):
                    scoped = f"{domain_id}::{alias}"
                    if scoped in aliases and aliases[scoped] != dataset_id:
                        errors.append(f"{path}: scoped alias collision {scoped!r}")
                    aliases[scoped] = str(dataset_id)
                for claim_id in item.get("claim_ids", []):
                    if claim_id not in claims:
                        errors.append(f"{path}: unknown claim_id {claim_id!r}")

        for finding in secret_findings(path):
            errors.append(f"{path}: possible {finding}; remove or review outside the catalog")

    for proposal_path in iter_proposal_files(root):
        for finding in secret_findings(proposal_path):
            errors.append(
                f"{proposal_path}: draft contains possible {finding}; proposal is blocked"
            )

    for (subject_id, predicate), grouped_claims in claim_groups.items():
        values = {str(item.get("value")) for item in grouped_claims}
        if len(values) <= 1:
            continue
        ids = {str(item.get("claim_id")) for item in grouped_claims}
        for claim in grouped_claims:
            expected = ids - {str(claim.get("claim_id"))}
            if not expected.issubset(set(claim.get("conflicts_with", []))):
                errors.append(
                    f"competing claims for {subject_id!r} / {predicate!r} "
                    "must declare conflicts_with"
                )
                break

    open_technical: dict[str, list[str]] = defaultdict(list)
    for technical_id, item in technical.items():
        if (
            review_status(item) == "accepted"
            and item.get("lifecycle_status") == "Active"
            and item.get("valid_to") is None
        ):
            open_technical[str(item.get("dataset_id"))].append(technical_id)
    for dataset_id, snapshot_ids in open_technical.items():
        if len(snapshot_ids) > 1:
            errors.append(
                f"Dataset {dataset_id!r} has multiple open accepted Active "
                f"technical snapshots: {sorted(snapshot_ids)!r}"
            )

    evidence_graph: dict[str, list[str]] = {
        evidence_id: [
            str(ref)
            for field in ("derived_from", "supersedes")
            for ref in item.get(field, [])
        ]
        for evidence_id, item in evidence.items()
    }
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit_evidence(evidence_id: str) -> bool:
        if evidence_id in visiting:
            return True
        if evidence_id in visited:
            return False
        visiting.add(evidence_id)
        if any(visit_evidence(ref) for ref in evidence_graph.get(evidence_id, [])):
            return True
        visiting.remove(evidence_id)
        visited.add(evidence_id)
        return False

    for evidence_id in evidence_graph:
        if visit_evidence(evidence_id):
            errors.append("Evidence lineage contains a cycle")
            break

    try:
        expected_index = build_index(root)
        index_path = root / "catalog-index.yaml"
        if index_path.exists() and load_document(index_path) != expected_index:
            errors.append(f"{index_path}: stale or hand-edited generated index")
    except CatalogError as exc:
        errors.append(str(exc))

    if baseline:
        old_records, _, baseline_errors = load_records(baseline)
        errors.extend(f"baseline: {error}" for error in baseline_errors)
        for key, old in old_records.items():
            current = records.get(key)
            if not current:
                if review_status(old) == "accepted":
                    errors.append(f"{key}: accepted record was deleted; deprecate it instead")
                continue
            previous_status = review_status(old)
            current_status = review_status(current)
            if not transition_allowed(previous_status, current_status):
                errors.append(
                    f"{key}: invalid review transition "
                    f"{previous_status!r} -> {current_status!r}"
                )
            kind = str(old.get("kind"))
            content_changed = without_review(old) != without_review(current)
            if content_changed and (
                kind in IMMUTABLE_KINDS or previous_status == "accepted"
            ):
                errors.append(f"{key}: immutable record content was modified")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog_root", type=Path)
    parser.add_argument("--baseline", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--standards-profile", type=Path)
    mode.add_argument(
        "--structural-only",
        action="store_true",
        help="Bootstrap check only; not a governed release gate",
    )
    parser.add_argument(
        "--as-of",
        help="RFC3339 instant used to enforce optional Evidence fresh_until values",
    )
    args = parser.parse_args()
    as_of = None
    if args.as_of:
        if not RFC3339_RE.fullmatch(args.as_of):
            print("ERROR: --as-of must be RFC3339", file=sys.stderr)
            return 2
        as_of = parse_time(args.as_of)
    profile = None
    if args.standards_profile:
        try:
            loaded_profile = load_document(args.standards_profile)
        except (CatalogError, OSError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if not isinstance(loaded_profile, dict):
            print("ERROR: standards profile must be an object", file=sys.stderr)
            return 2
        profile_errors = validate_profile(loaded_profile)
        if profile_errors:
            for error in profile_errors:
                print(f"ERROR: profile: {error}")
            return 2
        profile = loaded_profile
    errors = validate(
        args.catalog_root.resolve(),
        args.baseline.resolve() if args.baseline else None,
        as_of,
        profile,
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"\nCatalog validation failed with {len(errors)} error(s).")
        return 1
    if args.structural_only:
        print("Structural catalog validation passed; this is not a governed release gate.")
    else:
        print("Governed catalog validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
