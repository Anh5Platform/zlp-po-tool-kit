#!/usr/bin/env python3
"""Validate a ZaloPay UIUX workflow project workspace."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


EXPECTED_FILES = [
    "project.json",
    "00-preflight.md",
    "01-product-brief.md",
    "02-wireframe-prompt.md",
    "03-canonical-screen-set.md",
    "04-option-decision-log.md",
    "05-component-mapping.md",
    "06-warning-log.md",
    "07-interaction-graph.md",
    "08-production-qa.md",
    "09-handoff.md",
    "10-retrospective.md",
]

STAGES = {
    "0-onboarding",
    "1-idea",
    "2-wireframe",
    "3-freeze",
    "3.5-optioning",
    "4-production",
    "5-handoff",
    "complete",
}

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_ -]?key|access[_ -]?token|bearer)\s*[:=]\s*\S+"),
    re.compile(r"figd_[A-Za-z0-9_-]{10,}"),
]

DEFAULT_DESIGN_SYSTEM_URL = (
    "https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/"
    "Design-Systems-Zalopay-2.0"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", help="Project directory to validate")
    return parser.parse_args()


def main() -> int:
    root = Path(parse_args().project_dir).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        print(f"ERROR: not a directory: {root}", file=sys.stderr)
        return 2

    for filename in EXPECTED_FILES:
        if not (root / filename).is_file():
            errors.append(f"missing file: {filename}")

    config_path = root / "project.json"
    config = {}
    if config_path.is_file():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"invalid project.json: {exc}")

    if config:
        if config.get("schemaVersion") != 1:
            errors.append("schemaVersion must be 1")
        project = config.get("project", {})
        for key in ("name", "slug", "domain", "platform"):
            if not project.get(key):
                errors.append(f"project.{key} is required")
        stage = config.get("workflow", {}).get("currentStage")
        if stage not in STAGES:
            errors.append(f"invalid workflow.currentStage: {stage}")
        minimum = config.get("workflow", {}).get("minimumOptionsPerScreen")
        if not isinstance(minimum, int) or minimum < 2:
            errors.append("workflow.minimumOptionsPerScreen must be >= 2")
        maximum_batch = config.get("workflow", {}).get("maximumScreensPerBatch", 4)
        if not isinstance(maximum_batch, int) or not 1 <= maximum_batch <= 4:
            errors.append("workflow.maximumScreensPerBatch must be 1..4")
        sources = config.get("sources", {})
        archive = sources.get("wireframeArchive", "")
        index_path = sources.get("wireframeIndex", "")
        if archive and not isinstance(archive, str):
            errors.append("sources.wireframeArchive must be a string path")
        if index_path and not isinstance(index_path, str):
            errors.append("sources.wireframeIndex must be a string path")
        reference_urls = sources.get("uxdReferenceUrls", [])
        if "uxdReferenceUrls" not in sources:
            warnings.append("sources.uxdReferenceUrls missing; treated as empty")
        if not isinstance(reference_urls, list):
            errors.append("sources.uxdReferenceUrls must be a list")
        else:
            for index, url in enumerate(reference_urls):
                if not isinstance(url, str) or not url.startswith("https://"):
                    errors.append(
                        f"sources.uxdReferenceUrls[{index}] must be an HTTPS URL"
                    )
        design_system_url = sources.get("designSystemUrl")
        if not design_system_url:
            warnings.append(
                "sources.designSystemUrl missing; canonical ZaloPay DS URL assumed"
            )
        elif (
            not isinstance(design_system_url, str)
            or not design_system_url.startswith("https://")
        ):
            errors.append("sources.designSystemUrl must be an HTTPS URL")
        elif design_system_url != DEFAULT_DESIGN_SYSTEM_URL:
            warnings.append("sources.designSystemUrl overrides the package canonical URL")
        ds = config.get("designSystem", {})
        figma_mode = ds.get("figmaMode")
        if figma_mode not in {"free-local-kit", "workspace-library"}:
            errors.append(f"invalid designSystem.figmaMode: {figma_mode}")
        for key in (
            "componentLibraries",
            "iconLibraries",
            "illustrationLibraries",
            "forbiddenLibraries",
        ):
            if not isinstance(ds.get(key), list):
                errors.append(f"designSystem.{key} must be a list")
        if stage in {"3.5-optioning", "4-production", "5-handoff", "complete"}:
            if not index_path and not sources.get("wireframeUrl"):
                warnings.append(
                    "canonical wireframe source is not recorded in "
                    "sources.wireframeIndex or sources.wireframeUrl"
                )
            if figma_mode == "free-local-kit" and not ds.get("componentCatalog"):
                warnings.append("free-local-kit component catalog is not recorded")
            if figma_mode == "free-local-kit" and not ds.get("kitVersion"):
                warnings.append(
                    "kitVersion is UNSTAMPED; provenance warning only when "
                    "the local catalog resolves"
                )
            if figma_mode == "workspace-library" and not ds.get("componentLibraries"):
                warnings.append("workspace-library component allowlist is empty")
        if stage in {"4-production", "5-handoff", "complete"}:
            if config.get("approvals", {}).get("designOptions") != "APPROVED":
                errors.append("Step 4 requires approvals.designOptions=APPROVED")

    for path in root.iterdir():
        if not path.is_file() or path.suffix not in {".md", ".json", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "{{" in text or "}}" in text:
            warnings.append(f"unresolved template placeholder: {path.name}")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"possible secret in {path.name}")
                break

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"FAILED: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"OK: {root} ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
