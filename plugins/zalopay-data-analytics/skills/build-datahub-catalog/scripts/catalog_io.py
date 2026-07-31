#!/usr/bin/env python3
"""Shared deterministic I/O and validation helpers for catalog scripts."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

URN_RE = re.compile(
    r"^urn:li:dataset:\(urn:li:dataPlatform:[^,()]+,[^,()]+,[^,()]+\)$"
)
RFC3339_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
    "GitHub credential": re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "session cookie": re.compile(r"(?i)\b(?:PLAY_SESSION|cookie)\s*[:=]\s*\S{12,}"),
    "generic secret": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|password|token)\b\s*[:=]\s*['\"]?\S{12,}"
    ),
}


class CatalogError(ValueError):
    """A deterministic catalog parsing or validation error."""


def load_document(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise CatalogError(
                f"{path}: block-style YAML requires PyYAML; JSON-compatible YAML needs no dependency"
            ) from exc
        try:
            return yaml.safe_load(text)
        except Exception as exc:
            raise CatalogError(f"{path}: invalid YAML: {exc}") from exc


def dump_generated_yaml(value: Any) -> str:
    """Return deterministic JSON, which is valid YAML 1.2."""
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def canonical_hash(value: Any) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def iter_record_files(root: Path):
    for directory in (
        "datasets",
        "technical-metadata",
        "schemas",
        "claims",
        "relationships",
        "evidence",
        "domains",
    ):
        base = root / directory
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".yaml", ".yml", ".json"}:
                yield path


def iter_proposal_files(root: Path):
    """Yield every text-like proposal file so drafts receive safety scanning."""
    base = root / "drafts"
    if not base.exists():
        return
    for path in sorted(base.rglob("*")):
        if path.is_file() and path.suffix.lower() in {
            ".yaml",
            ".yml",
            ".json",
            ".md",
            ".txt",
        }:
            yield path


def review_status(record: dict[str, Any]) -> str:
    review = record.get("review")
    return review.get("status", "") if isinstance(review, dict) else ""


def valid_review(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    review = record.get("review")
    if not isinstance(review, dict):
        return ["missing review object"]
    status = review.get("status")
    allowed = {"draft", "reviewed", "accepted", "rejected", "deprecated"}
    if status not in allowed:
        errors.append(f"invalid review status: {status!r}")
    if status in allowed - {"draft"}:
        if not review.get("reviewed_by"):
            errors.append(f"{status} record requires reviewed_by")
        if not RFC3339_RE.fullmatch(str(review.get("reviewed_at", ""))):
            errors.append(f"{status} record requires RFC3339 reviewed_at")
    return errors


def transition_allowed(previous: str, current: str) -> bool:
    if previous == current:
        return True
    return (previous, current) in {
        ("draft", "reviewed"),
        ("draft", "rejected"),
        ("reviewed", "accepted"),
        ("reviewed", "rejected"),
        ("accepted", "deprecated"),
    }


def without_review(record: dict[str, Any]) -> dict[str, Any]:
    """Return record content whose governance transition may be compared safely."""
    return {key: value for key, value in record.items() if key != "review"}


def evidence_source_key(record: dict[str, Any]) -> str:
    return canonical_hash(
        {
            "source_identity": record.get("source_identity"),
            "source_revision": record.get("source_revision"),
            "content_hash": record.get("content_hash"),
        }
    )


def expected_evidence_id(record: dict[str, Any]) -> str:
    return "evidence:" + evidence_source_key(record).removeprefix("sha256:")[:24]


def split_field_ref(value: str) -> tuple[str, str] | None:
    if "#" not in value:
        return None
    dataset_id, field = value.rsplit("#", 1)
    return (dataset_id, field) if dataset_id and field else None


def secret_findings(path: Path) -> list[str]:
    return secret_findings_text(path.read_text(encoding="utf-8"))


def secret_findings_text(text: str) -> list[str]:
    findings = []
    for label, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            findings.append(label)
    return findings
