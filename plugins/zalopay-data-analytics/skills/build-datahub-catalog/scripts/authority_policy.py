#!/usr/bin/env python3
"""Deterministic fact-authority and conditional-enrichment helpers."""

from __future__ import annotations

from typing import Any


def resolve_fact(
    profile: dict[str, Any],
    fact: str,
    assertions: list[dict[str, Any]],
) -> dict[str, Any]:
    ordered_sources = profile.get("authority_by_fact", {}).get(fact, [])
    priority = {source: index for index, source in enumerate(ordered_sources)}
    eligible = [
        item
        for item in assertions
        if item.get("source_kind") in priority
        and item.get("evidence_id")
        and item.get("value_fingerprint")
    ]
    eligible.sort(
        key=lambda item: (
            priority[str(item["source_kind"])],
            str(item["evidence_id"]),
        )
    )
    ignored = [
        item
        for item in assertions
        if item.get("source_kind") not in priority
    ]
    if not eligible:
        return {
            "status": "UNKNOWN",
            "fact": fact,
            "selected": None,
            "conflicts": [],
            "ignored_out_of_scope": ignored,
        }
    fingerprints = {str(item["value_fingerprint"]) for item in eligible}
    conflicts = eligible if len(fingerprints) > 1 else []
    return {
        "status": "CONFLICT" if conflicts else "RESOLVED",
        "fact": fact,
        "selected": eligible[0],
        "conflicts": conflicts,
        "ignored_out_of_scope": ignored,
    }


def should_enrich_documentation(
    profile: dict[str, Any],
    *,
    missing_business_meaning: bool = False,
    stale_business_evidence: bool = False,
    ambiguous_owner: bool = False,
    user_requested: bool = False,
) -> bool:
    configured = set(
        profile.get("confluence_enrichment", {}).get("triggers", [])
    )
    active = {
        name
        for name, enabled in {
            "missing_business_meaning": missing_business_meaning,
            "stale_business_evidence": stale_business_evidence,
            "ambiguous_owner": ambiguous_owner,
            "user_requested": user_requested,
        }.items()
        if enabled
    }
    return bool(configured & active)


def documentation_access_result(status: int | str) -> dict[str, Any]:
    if status in (401, 403):
        return {
            "status": "BLOCKED_REAUTH",
            "business_truth_fallback": False,
        }
    if status in ("unavailable", "ambiguous"):
        return {
            "status": "EVIDENCE_GAP",
            "business_truth_fallback": False,
        }
    return {
        "status": "AVAILABLE",
        "business_truth_fallback": False,
    }
