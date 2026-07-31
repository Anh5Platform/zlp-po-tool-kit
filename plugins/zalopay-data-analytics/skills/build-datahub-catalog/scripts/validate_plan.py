#!/usr/bin/env python3
"""Validate a v2 executor handoff against its governed catalog and profile."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from authority_policy import resolve_fact
from catalog_io import (
    CatalogError,
    RFC3339_RE,
    URN_RE,
    canonical_hash,
    load_document,
    review_status,
    split_field_ref,
)
from validate_catalog import (
    field_names,
    load_records,
    parse_time,
    validate as validate_catalog_records,
)
from validate_profile import validate_profile


def parse_boundary(value: str) -> date | datetime:
    try:
        if "T" in value:
            return parse_time(value)
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid ISO date/time {value!r}") from exc


def validate_plan(
    plan: dict[str, Any],
    catalog_root: Path | None = None,
    as_of: datetime | None = None,
    profile: dict[str, Any] | None = None,
) -> list[str]:
    errors: list[str] = []
    if plan.get("plan_version") != 2:
        errors.append("plan_version must be 2")
    decision = plan.get("decision")
    if decision not in {"READY", "READY_WITH_GAPS", "NOT_READY"}:
        errors.append("decision must be READY, READY_WITH_GAPS, or NOT_READY")
    if decision in {"READY", "READY_WITH_GAPS"}:
        if catalog_root is None:
            errors.append(f"{decision} requires catalog_root cross-validation")
        if profile is None:
            errors.append(f"{decision} requires a standards profile")
        if as_of is None:
            errors.append(f"{decision} requires an explicit as_of instant")
    for field in ("business_question", "grain"):
        if not plan.get(field):
            errors.append(f"{field} is required")

    analysis_start: date | datetime | None = None
    analysis_end: date | datetime | None = None
    time_range = plan.get("time_range")
    if not isinstance(time_range, dict) or not all(
        time_range.get(field) for field in ("start", "end", "timezone")
    ):
        errors.append("time_range requires start, end, and timezone")
    else:
        try:
            analysis_start = parse_boundary(str(time_range["start"]))
            analysis_end = parse_boundary(str(time_range["end"]))
            if type(analysis_start) is not type(analysis_end):
                errors.append("time_range start and end must use the same ISO precision")
            elif analysis_start > analysis_end:
                errors.append("time_range start must be before or equal to end")
        except ValueError as exc:
            errors.append(str(exc))

    sources = plan.get("selected_sources")
    if not isinstance(sources, list):
        errors.append("selected_sources must be a list")
        sources = []
    for index, source in enumerate(sources):
        prefix = f"selected_sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if not URN_RE.fullmatch(str(source.get("dataset_id", ""))):
            errors.append(f"{prefix}.dataset_id must be a canonical DataHub URN")
        for field in (
            "technical_snapshot_id",
            "schema_snapshot_id",
            "partition_range",
            "fields",
            "access_profile",
            "evidence_limitations",
        ):
            if not source.get(field):
                errors.append(f"{prefix}.{field} is required")
        fields = source.get("fields", [])
        if not isinstance(fields, list):
            errors.append(f"{prefix}.fields must be a list")
        else:
            for field_index, selected in enumerate(fields):
                field_prefix = f"{prefix}.fields[{field_index}]"
                if not isinstance(selected, dict):
                    errors.append(f"{field_prefix} must be an object")
                    continue
                for field in (
                    "name",
                    "classification",
                    "purpose",
                    "allowed_handling",
                    "export_policy",
                    "minimization",
                    "authority_evidence_ids",
                ):
                    if not selected.get(field):
                        errors.append(f"{field_prefix}.{field} is required")

    joins = plan.get("joins")
    if not isinstance(joins, list):
        errors.append("joins must be a list")
        joins = []
    for index, join in enumerate(joins):
        prefix = f"joins[{index}]"
        for field in ("relationship_id", "evidence_ids"):
            if not isinstance(join, dict) or not join.get(field):
                errors.append(f"{prefix}.{field} is required")

    for field in (
        "privacy_controls",
        "validations",
        "rejected_candidates",
        "unresolved_blockers",
        "allowed_validation_checks",
        "blocked_claims",
        "validation_requests",
        "authority_conflicts",
    ):
        if not isinstance(plan.get(field), list):
            errors.append(f"{field} must be a list")

    requests = plan.get("validation_requests", [])
    if requests and profile is None:
        errors.append("validation_requests require a validated standards profile")
    query_policy = profile.get("bounded_query", {}) if profile else {}
    allowed_checks = plan.get("allowed_validation_checks", [])
    if allowed_checks and profile is None:
        errors.append("allowed_validation_checks require a validated standards profile")
    elif profile and set(allowed_checks) - set(query_policy.get("allowed_checks", [])):
        errors.append("allowed_validation_checks exceed standards profile")
    for index, request in enumerate(requests):
        prefix = f"validation_requests[{index}]"
        if not isinstance(request, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if request.get("request_type") != "bounded_query":
            errors.append(f"{prefix}.request_type must be bounded_query")
        checks = request.get("checks")
        if not isinstance(checks, list) or not checks:
            errors.append(f"{prefix}.checks must be non-empty")
        elif profile and set(checks) - set(query_policy.get("allowed_checks", [])):
            errors.append(f"{prefix}.checks exceed standards profile")
        if isinstance(checks, list) and set(checks) - set(allowed_checks):
            errors.append(f"{prefix}.checks exceed allowed_validation_checks")
        partitions = request.get("partition_scope")
        if not isinstance(partitions, list) or not partitions:
            errors.append(f"{prefix}.partition_scope must be non-empty")
        elif profile and len(partitions) > int(query_policy.get("max_partitions", 0)):
            errors.append(f"{prefix}.partition_scope exceeds standards profile")
        if isinstance(partitions, list) and any(
            not isinstance(item, dict)
            or not item
            or any(
                not isinstance(key, str)
                or not key
                or not isinstance(value, str)
                or not value
                or any(marker in value for marker in ("..", "*", "{", "}"))
                for key, value in item.items()
            )
            for item in partitions
        ):
            errors.append(
                f"{prefix}.partition_scope must list exact partition objects"
            )
        for field in (
            "sources",
            "relationship_ids",
            "authorised_executor",
        ):
            if field not in request or request.get(field) in (None, ""):
                errors.append(f"{prefix}.{field} is required")
        request_sources = request.get("sources")
        if not isinstance(request_sources, list) or not request_sources:
            errors.append(f"{prefix}.sources must be non-empty")
            request_sources = []
        for source_index, request_source in enumerate(request_sources):
            source_prefix = f"{prefix}.sources[{source_index}]"
            if not isinstance(request_source, dict):
                errors.append(f"{source_prefix} must be an object")
                continue
            if not URN_RE.fullmatch(str(request_source.get("dataset_id", ""))):
                errors.append(
                    f"{source_prefix}.dataset_id must be a canonical DataHub URN"
                )
            for field in (
                "technical_snapshot_id",
                "schema_snapshot_id",
                "fields",
            ):
                if not request_source.get(field):
                    errors.append(f"{source_prefix}.{field} is required")
        if (
            isinstance(checks, list)
            and "join_validation" in checks
            and len(request_sources) < 2
        ):
            errors.append(f"{prefix}.sources requires both join endpoints")
        if not isinstance(request.get("relationship_ids"), list):
            errors.append(f"{prefix}.relationship_ids must be a list")
        elif isinstance(checks, list) and "join_validation" in checks and not request.get(
            "relationship_ids"
        ):
            errors.append(
                f"{prefix}.relationship_ids is required for join_validation"
            )
        if request.get("aggregate_only") is not True:
            errors.append(f"{prefix}.aggregate_only must be true")
        if request.get("row_samples") not in (False, 0):
            errors.append(f"{prefix}.row_samples must be false")
        query_hash = str(request.get("query_spec_hash", ""))
        if not query_hash.startswith("sha256:") or len(query_hash) != 71:
            errors.append(f"{prefix}.query_spec_hash must be SHA-256")
        hash_payload = {
            key: request.get(key)
            for key in (
                "request_type",
                "checks",
                "partition_scope",
                "sources",
                "relationship_ids",
                "aggregate_only",
                "row_samples",
                "privacy_controls",
                "authorised_executor",
            )
        }
        if query_hash.startswith("sha256:") and query_hash != canonical_hash(hash_payload):
            errors.append(f"{prefix}.query_spec_hash does not match request")
        if not isinstance(request.get("privacy_controls"), list) or not request.get(
            "privacy_controls"
        ):
            errors.append(f"{prefix}.privacy_controls must be non-empty")

    blockers = plan.get("unresolved_blockers", [])
    handoff = plan.get("executor_handoff")
    if not isinstance(handoff, dict):
        errors.append("executor_handoff must be an object")
        handoff = {}
    executable = handoff.get("executable")
    if decision == "READY":
        if not sources:
            errors.append("READY requires at least one selected source")
        if blockers or plan.get("blocked_claims"):
            errors.append("READY cannot contain blockers or blocked claims")
        if plan.get("authority_conflicts"):
            errors.append("READY cannot contain authority conflicts")
        if executable is not True:
            errors.append("READY requires executor_handoff.executable=true")
    elif decision == "READY_WITH_GAPS":
        if not blockers or not plan.get("blocked_claims"):
            errors.append(
                "READY_WITH_GAPS requires unresolved_blockers and blocked_claims"
            )
        if not plan.get("allowed_validation_checks"):
            errors.append("READY_WITH_GAPS requires allowed_validation_checks")
        if executable is True:
            if not requests:
                errors.append(
                    "executable READY_WITH_GAPS requires validation_requests"
                )
            if handoff.get("execution_mode") != "validation_only":
                errors.append(
                    "executable READY_WITH_GAPS requires execution_mode=validation_only"
                )
        elif executable is not False:
            errors.append("READY_WITH_GAPS executor_handoff.executable must be boolean")
    elif decision == "NOT_READY" and executable is not False:
        errors.append("NOT_READY requires executor_handoff.executable=false")

    if executable:
        for field in ("authorised_environment", "expected_output_grain"):
            if not handoff.get(field):
                errors.append(f"executable handoff requires {field}")

    if catalog_root:
        effective_as_of = as_of or datetime.now(timezone.utc)
        records, _, catalog_errors = load_records(catalog_root)
        errors.extend(f"catalog: {error}" for error in catalog_errors)
        errors.extend(
            f"catalog: {error}"
            for error in validate_catalog_records(
                catalog_root, None, None, profile
            )
        )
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
        schemas = {
            key.split(":", 1)[1]: value
            for key, value in records.items()
            if key.startswith("SchemaSnapshot:")
        }
        relationships = {
            key.split(":", 1)[1]: value
            for key, value in records.items()
            if key.startswith("Relationship:")
        }
        evidence = {
            key.split(":", 1)[1]: value
            for key, value in records.items()
            if key.startswith("Evidence:")
        }

        def require_evidence(
            evidence_id: str, prefix: str, required_scope: str | None = None
        ) -> None:
            item = evidence.get(evidence_id)
            if not item:
                errors.append(f"{prefix} references unknown evidence {evidence_id!r}")
                return
            if decision == "READY" and review_status(item) != "accepted":
                errors.append(f"{prefix} evidence {evidence_id!r} is not accepted")
            fresh_until = item.get("fresh_until")
            if decision == "READY" and not fresh_until:
                errors.append(f"{prefix} evidence {evidence_id!r} has no freshness bound")
            elif fresh_until and parse_time(str(fresh_until)) < effective_as_of:
                errors.append(f"{prefix} evidence {evidence_id!r} is stale")
            observed_at = item.get("observed_at")
            if observed_at and parse_time(str(observed_at)) > effective_as_of:
                errors.append(
                    f"{prefix} evidence {evidence_id!r} was observed after as_of"
                )
            if required_scope:
                scopes = set(map(str, item.get("authority_scope", [])))
                if required_scope not in scopes:
                    errors.append(
                        f"{prefix} evidence {evidence_id!r} lacks "
                        f"{required_scope!r} authority scope"
                    )
                if profile:
                    allowed_sources = profile.get("authority_by_fact", {}).get(
                        required_scope, []
                    )
                    if item.get("evidence_kind") not in allowed_sources:
                        errors.append(
                            f"{prefix} evidence {evidence_id!r} source is not "
                            f"authoritative for {required_scope!r}"
                        )

        def require_authority_group(
            evidence_ids: list[str],
            prefix: str,
            fact: str,
            expected_fingerprint: str,
        ) -> None:
            if not evidence_ids:
                errors.append(f"{prefix} has no evidence for {fact!r}")
                return
            assertions = []
            for evidence_id in evidence_ids:
                evidence_id = str(evidence_id)
                require_evidence(evidence_id, prefix, fact)
                item = evidence.get(evidence_id)
                if not item:
                    continue
                fingerprints = item.get("observation_scope", {}).get(
                    "fact_fingerprints", {}
                )
                fingerprint = (
                    fingerprints.get(fact)
                    if isinstance(fingerprints, dict)
                    else None
                )
                if not fingerprint:
                    errors.append(
                        f"{prefix} evidence {evidence_id!r} lacks "
                        f"{fact!r} value fingerprint"
                    )
                    continue
                if fingerprint != expected_fingerprint:
                    errors.append(
                        f"{prefix} evidence {evidence_id!r} {fact!r} "
                        "fingerprint does not match governed value"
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
                    errors.append(f"{prefix} has derived authority conflict for {fact!r}")

        privacy_rules = profile.get("privacy", {}).get("rules", []) if profile else []

        def validate_field_privacy(
            selected: dict[str, Any],
            schema_field: dict[str, Any],
            prefix: str,
        ) -> None:
            classification = selected.get("classification")
            if classification != schema_field.get("pii"):
                errors.append(
                    f"{prefix} classification does not match pinned schema pii"
                )
            matching = [
                rule
                for rule in privacy_rules
                if rule.get("classification") == classification
                and selected.get("purpose") in rule.get("purposes", [])
            ]
            if not matching:
                errors.append(f"{prefix} has no matching privacy policy rule")
                return
            rule = matching[0]
            for selected_field, rule_field in (
                ("allowed_handling", "allowed_handling"),
                ("export_policy", "export_policy"),
                ("minimization", "minimization"),
            ):
                if selected.get(selected_field) not in rule.get(rule_field, []):
                    errors.append(
                        f"{prefix}.{selected_field} violates privacy policy"
                    )

        for index, source in enumerate(sources):
            prefix = f"selected_sources[{index}]"
            dataset_id = str(source.get("dataset_id", ""))
            dataset = datasets.get(dataset_id)
            tech = technical.get(str(source.get("technical_snapshot_id", "")))
            schema = schemas.get(str(source.get("schema_snapshot_id", "")))
            if not dataset:
                errors.append(f"{prefix} references unknown Dataset")
            elif decision == "READY" and review_status(dataset) != "accepted":
                errors.append(f"{prefix} Dataset is not accepted")
            if dataset:
                require_authority_group(
                    [str(item) for item in dataset.get("evidence_ids", [])],
                    prefix,
                    "canonical_identity",
                    canonical_hash(dataset_id),
                )
            if not tech or tech.get("dataset_id") != dataset_id:
                errors.append(f"{prefix} technical snapshot does not belong to Dataset")
            else:
                if tech.get("schema_snapshot_id") != source.get("schema_snapshot_id"):
                    errors.append(f"{prefix} schema is not pinned by technical snapshot")
                if decision == "READY" and (
                    review_status(tech) != "accepted"
                    or tech.get("lifecycle_status") != "Active"
                ):
                    errors.append(f"{prefix} technical source is not accepted and Active")
                if parse_time(str(tech.get("observed_at"))) > effective_as_of:
                    errors.append(f"{prefix} technical snapshot is after as_of")
                valid_from = tech.get("valid_from")
                valid_to = tech.get("valid_to")
                if valid_from and parse_time(str(valid_from)) > effective_as_of:
                    errors.append(f"{prefix} technical snapshot is not yet valid")
                if valid_to and parse_time(str(valid_to)) < effective_as_of:
                    errors.append(f"{prefix} technical snapshot is no longer valid")
                tech_evidence_ids = [
                    str(item) for item in tech.get("evidence_ids", [])
                ]
                require_authority_group(
                    tech_evidence_ids,
                    prefix,
                    "path",
                    canonical_hash(
                        {
                            "dataset_id": dataset_id,
                            "locations": tech.get("locations", []),
                        }
                    ),
                )
                require_authority_group(
                    tech_evidence_ids,
                    prefix,
                    "lifecycle_status",
                    canonical_hash(
                        {
                            "dataset_id": dataset_id,
                            "lifecycle_status": tech.get("lifecycle_status"),
                        }
                    ),
                )
                eligible_technical = [
                    item
                    for item in technical.values()
                    if item.get("dataset_id") == dataset_id
                    and item.get("lifecycle_status") == "Active"
                    and review_status(item) == "accepted"
                    and parse_time(str(item.get("observed_at"))) <= effective_as_of
                    and (
                        not item.get("valid_from")
                        or parse_time(str(item.get("valid_from"))) <= effective_as_of
                    )
                    and (
                        not item.get("valid_to")
                        or parse_time(str(item.get("valid_to"))) >= effective_as_of
                    )
                ]
                if eligible_technical:
                    latest_observed = max(
                        parse_time(str(item.get("observed_at")))
                        for item in eligible_technical
                    )
                    latest = [
                        item
                        for item in eligible_technical
                        if parse_time(str(item.get("observed_at"))) == latest_observed
                    ]
                    if len(latest) > 1:
                        errors.append(
                            f"{prefix} has ambiguous latest technical snapshots"
                        )
                    elif latest[0].get("technical_snapshot_id") != source.get(
                        "technical_snapshot_id"
                    ):
                        errors.append(
                            f"{prefix} does not select latest valid technical snapshot"
                        )
            if not schema or schema.get("dataset_id") != dataset_id:
                errors.append(f"{prefix} schema snapshot does not belong to Dataset")
            else:
                known_fields = field_names(schema)
                schema_fields = {
                    str(item.get("name")): item
                    for item in schema.get("fields", [])
                    if isinstance(item, dict)
                }
                for selected in source.get("fields", []):
                    if isinstance(selected, dict) and selected.get("name") not in known_fields:
                        errors.append(
                            f"{prefix} field {selected.get('name')!r} absent from snapshot"
                        )
                    if isinstance(selected, dict):
                        require_authority_group(
                            [
                                str(item)
                                for item in selected.get(
                                    "authority_evidence_ids", []
                                )
                            ],
                            prefix,
                            "schema",
                            canonical_hash(
                                {
                                    "dataset_id": dataset_id,
                                    "schema_fingerprint": schema.get("fingerprint"),
                                }
                            ),
                        )
                        pinned_field = schema_fields.get(str(selected.get("name")))
                        if pinned_field:
                            validate_field_privacy(selected, pinned_field, prefix)
            if decision == "READY" and schema and review_status(schema) != "accepted":
                errors.append(f"{prefix} schema snapshot is not accepted")
            if schema:
                if parse_time(str(schema.get("observed_at"))) > effective_as_of:
                    errors.append(f"{prefix} schema snapshot is after as_of")
                require_authority_group(
                    [str(item) for item in schema.get("evidence_ids", [])],
                    prefix,
                    "schema",
                    canonical_hash(
                        {
                            "dataset_id": dataset_id,
                            "schema_fingerprint": schema.get("fingerprint"),
                        }
                    ),
                )

        selected_by_snapshot = {
            str(source.get("schema_snapshot_id")): source
            for source in sources
            if isinstance(source, dict)
        }
        for index, join in enumerate(joins):
            relationship_id = str(join.get("relationship_id", ""))
            relationship = relationships.get(relationship_id)
            if not relationship:
                errors.append(f"joins[{index}] references unknown Relationship")
            elif decision == "READY" and review_status(relationship) != "accepted":
                errors.append(f"joins[{index}] Relationship is not accepted")
            if relationship and decision == "READY":
                if relationship.get("cardinality") == "unknown":
                    errors.append(
                        f"joins[{index}] cardinality cannot be unknown for READY"
                    )
                for side in ("left", "right"):
                    snapshot_id = str(relationship.get(f"{side}_snapshot_id", ""))
                    selected_source = selected_by_snapshot.get(snapshot_id)
                    if not selected_source:
                        errors.append(
                            f"joins[{index}] {side} snapshot is not a selected source"
                        )
                        continue
                    parsed = split_field_ref(
                        str(relationship.get(f"{side}_field", ""))
                    )
                    selected_fields = {
                        item.get("name")
                        for item in selected_source.get("fields", [])
                        if isinstance(item, dict)
                    }
                    if not parsed or parsed[1] not in selected_fields:
                        errors.append(
                            f"joins[{index}] {side} join field is not selected "
                            "under the privacy contract"
                        )
                for boundary, is_start in (
                    (relationship.get("valid_from"), True),
                    (relationship.get("valid_to"), False),
                ):
                    if not boundary:
                        continue
                    try:
                        parsed_boundary = parse_boundary(str(boundary))
                        comparison = (
                            effective_as_of
                            if isinstance(parsed_boundary, datetime)
                            else effective_as_of.date()
                        )
                        if (is_start and parsed_boundary > comparison) or (
                            not is_start and parsed_boundary < comparison
                        ):
                            errors.append(
                                f"joins[{index}] Relationship is outside validity"
                            )
                    except ValueError:
                        errors.append(
                            f"joins[{index}] Relationship validity is not ISO"
                        )
                if analysis_start is not None and analysis_end is not None:
                    relationship_start = relationship.get("valid_from")
                    relationship_end = relationship.get("valid_to")

                    def as_date(value: date | datetime) -> date:
                        return value.date() if isinstance(value, datetime) else value

                    try:
                        if relationship_start and as_date(
                            parse_boundary(str(relationship_start))
                        ) > as_date(analysis_start):
                            errors.append(
                                f"joins[{index}] Relationship does not cover "
                                "analysis start"
                            )
                        if relationship_end and as_date(
                            parse_boundary(str(relationship_end))
                        ) < as_date(analysis_end):
                            errors.append(
                                f"joins[{index}] Relationship does not cover "
                                "analysis end"
                            )
                    except ValueError:
                        errors.append(
                            f"joins[{index}] Relationship cannot be compared "
                            "to analysis time_range"
                        )
            join_evidence_ids = [
                str(item) for item in join.get("evidence_ids", [])
            ]
            require_authority_group(
                join_evidence_ids,
                f"joins[{index}]",
                "join_validation",
                canonical_hash(
                    {
                        "left_snapshot_id": relationship.get("left_snapshot_id")
                        if relationship
                        else None,
                        "left_field": relationship.get("left_field")
                        if relationship
                        else None,
                        "right_snapshot_id": relationship.get("right_snapshot_id")
                        if relationship
                        else None,
                        "right_field": relationship.get("right_field")
                        if relationship
                        else None,
                        "cardinality": relationship.get("cardinality")
                        if relationship
                        else None,
                        "casts": relationship.get("casts")
                        if relationship
                        else None,
                        "valid_from": relationship.get("valid_from")
                        if relationship
                        else None,
                        "valid_to": relationship.get("valid_to")
                        if relationship
                        else None,
                        "validation_scope": relationship.get("validation_scope")
                        if relationship
                        else None,
                    }
                ),
            )
            if relationship and set(join_evidence_ids) != set(
                map(str, relationship.get("evidence_ids", []))
            ):
                errors.append(
                    f"joins[{index}] evidence does not match governed Relationship"
                )

        for index, request in enumerate(requests):
            prefix = f"validation_requests[{index}]"
            request_sources_by_snapshot: dict[str, dict[str, Any]] = {}
            for request_source in request.get("sources", []):
                if not isinstance(request_source, dict):
                    continue
                matching_source = next(
                    (
                        source
                        for source in sources
                        if source.get("dataset_id")
                        == request_source.get("dataset_id")
                        and source.get("technical_snapshot_id")
                        == request_source.get("technical_snapshot_id")
                        and source.get("schema_snapshot_id")
                        == request_source.get("schema_snapshot_id")
                    ),
                    None,
                )
                if not matching_source:
                    errors.append(
                        f"{prefix} does not pin a selected governed source"
                    )
                    continue
                selected_names = {
                    item.get("name")
                    for item in matching_source.get("fields", [])
                    if isinstance(item, dict)
                }
                if set(request_source.get("fields", [])) - selected_names:
                    errors.append(
                        f"{prefix}.sources fields exceed selected governed fields"
                    )
                request_sources_by_snapshot[
                    str(request_source.get("schema_snapshot_id"))
                ] = request_source
            if set(request.get("relationship_ids", [])) - set(relationships):
                errors.append(f"{prefix} references unknown Relationship")
            planned_relationship_ids = {
                str(join.get("relationship_id"))
                for join in joins
                if isinstance(join, dict)
            }
            if set(request.get("relationship_ids", [])) - planned_relationship_ids:
                errors.append(
                    f"{prefix}.relationship_ids must be a subset of plan joins"
                )
            for relationship_id in request.get("relationship_ids", []):
                relationship = relationships.get(str(relationship_id))
                if not relationship:
                    continue
                for side in ("left", "right"):
                    snapshot_id = str(
                        relationship.get(f"{side}_snapshot_id", "")
                    )
                    request_source = request_sources_by_snapshot.get(snapshot_id)
                    parsed = split_field_ref(
                        str(relationship.get(f"{side}_field", ""))
                    )
                    if not request_source:
                        errors.append(
                            f"{prefix} omits {side} Relationship endpoint"
                        )
                    elif not parsed or parsed[1] not in set(
                        request_source.get("fields", [])
                    ):
                        errors.append(
                            f"{prefix} omits {side} Relationship field"
                        )
            if request.get("authorised_executor") != handoff.get(
                "authorised_environment"
            ):
                errors.append(f"{prefix}.authorised_executor does not match handoff")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_plan", type=Path)
    parser.add_argument("--catalog-root", type=Path)
    parser.add_argument("--as-of")
    parser.add_argument("--standards-profile", type=Path)
    args = parser.parse_args()
    try:
        plan = load_document(args.analysis_plan)
        profile = (
            load_document(args.standards_profile) if args.standards_profile else None
        )
    except (CatalogError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not isinstance(plan, dict):
        print("ERROR: analysis plan must be an object", file=sys.stderr)
        return 2
    if profile is not None:
        if not isinstance(profile, dict):
            print("ERROR: standards profile must be an object", file=sys.stderr)
            return 2
        profile_errors = validate_profile(profile)
        if profile_errors:
            for error in profile_errors:
                print(f"ERROR: profile: {error}")
            return 2
    as_of = None
    if args.as_of:
        if not RFC3339_RE.fullmatch(args.as_of):
            print("ERROR: --as-of must be RFC3339", file=sys.stderr)
            return 2
        as_of = parse_time(args.as_of)
    errors = validate_plan(
        plan,
        args.catalog_root.resolve() if args.catalog_root else None,
        as_of,
        profile,
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Analysis plan validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
