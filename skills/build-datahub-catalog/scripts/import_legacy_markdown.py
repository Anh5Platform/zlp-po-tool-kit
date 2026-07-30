#!/usr/bin/env python3
"""Create an isolated v2 draft proposal from a legacy Markdown catalog."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from catalog_io import (
    canonical_hash,
    dump_generated_yaml,
    expected_evidence_id,
    secret_findings_text,
)


def source_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def extract_crosswalk(text: str) -> dict:
    headings = [
        match.group(2).strip()
        for match in re.finditer(r"^(#{1,6})\s+(.+?)\s*$", text, flags=re.MULTILINE)
    ]
    paths = sorted(
        set(
            re.findall(
                r"\b(?:hdfs|s3a?|abfss?)://[^\s`'\"<>)]+",
                text,
                flags=re.IGNORECASE,
            )
        )
    )
    return {
        "heading_aliases": headings,
        "candidate_locations": paths,
        "promotion_status": "draft_only",
    }


def build_proposal(text: str, source_id: str, observed_at: str) -> dict:
    content_hash = source_hash(text)
    evidence = {
        "catalog_version": 2,
        "kind": "Evidence",
        "evidence_kind": "legacy_source",
        "source_identity": source_id,
        "source_revision": content_hash,
        "observed_at": observed_at,
        "locator": f"legacy:{source_id}",
        "content_hash": content_hash,
        "authority_scope": ["documentation"],
        "derived_from": [],
        "supersedes": [],
        "captured_by": {
            "tool": "import_legacy_markdown",
            "version": "2",
        },
        "observation_scope": {
            "content_type": "markdown",
            "row_data_collected": False,
            "fact_fingerprints": {
                "documentation": content_hash,
            },
        },
        "limitations": (
            "Legacy text is unverified and cannot establish current paths, schema, "
            "business rules, or metrics."
        ),
        "review": {
            "status": "draft",
            "reviewed_by": None,
            "reviewed_at": None,
        },
    }
    evidence["evidence_id"] = expected_evidence_id(evidence)
    return {
        "proposal_version": 1,
        "proposal_type": "legacy_catalog_import",
        "source_id": source_id,
        "source_hash": content_hash,
        "evidence": evidence,
        "crosswalk": extract_crosswalk(text),
        "required_actions": [
            "Re-resolve every Dataset URN in DataHub.",
            "Revalidate paths, lifecycle status, and schema through authoritative sources.",
            "Review business claims and ownership evidence.",
            "Apply accepted records only on a candidate private-catalog branch.",
        ],
        "auto_promote": False,
        "proposal_hash": canonical_hash(
            {
                "source_id": source_id,
                "source_hash": content_hash,
                "crosswalk": extract_crosswalk(text),
            }
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy_markdown", type=Path)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--observed-at")
    args = parser.parse_args()
    if args.write and not args.output:
        print("ERROR: --write requires --output", file=sys.stderr)
        return 2
    try:
        text = args.legacy_markdown.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    observed_at = args.observed_at or datetime.now(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )
    proposal = build_proposal(text, args.source_id, observed_at)
    safety_findings = secret_findings_text(text)
    summary = {
        "proposal_hash": proposal["proposal_hash"],
        "source_hash": proposal["source_hash"],
        "heading_alias_count": len(proposal["crosswalk"]["heading_aliases"]),
        "candidate_location_count": len(proposal["crosswalk"]["candidate_locations"]),
        "auto_promote": False,
        "write_requested": args.write,
        "safety_status": "blocked" if safety_findings else "clear",
    }
    if args.write and safety_findings:
        print(
            "ERROR: legacy source contains credential-like material; "
            "sanitise it before writing a proposal",
            file=sys.stderr,
        )
        return 1
    if args.write:
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        (output / "proposal.json").write_text(
            dump_generated_yaml(proposal), encoding="utf-8"
        )
        print(json.dumps({**summary, "output": str(output)}, indent=2, sort_keys=True))
    else:
        print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
