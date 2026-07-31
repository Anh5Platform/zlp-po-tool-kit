#!/usr/bin/env python3
"""Create a resumable project workspace for the ZaloPay UIUX workflow."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path


STAGES = [
    "0-onboarding",
    "1-idea",
    "2-wireframe",
    "3-freeze",
    "3.5-optioning",
    "4-production",
    "5-handoff",
    "complete",
]

DEFAULT_DESIGN_SYSTEM_URL = (
    "https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/"
    "Design-Systems-Zalopay-2.0"
)


def slugify(value: str) -> str:
    value = value.replace("Đ", "D").replace("đ", "d")
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
    return value or "uiux-project"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Human-readable project name")
    parser.add_argument("--domain", required=True, help="Product domain")
    parser.add_argument("--output", default="./uiux-projects", help="Parent output directory")
    parser.add_argument("--slug", help="Optional project slug")
    parser.add_argument("--owner", default="", help="PO/PM owner")
    parser.add_argument("--platform", default="ZaloPay mobile app", help="Target platform")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    slug = args.slug or slugify(args.name)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        print(f"ERROR: invalid slug: {slug}", file=sys.stderr)
        return 2

    target = Path(args.output).expanduser().resolve() / slug
    if target.exists():
        print(f"ERROR: target already exists: {target}", file=sys.stderr)
        return 2

    template_dir = Path(__file__).resolve().parent.parent / "assets" / "project-template"
    if not template_dir.is_dir():
        print(f"ERROR: template directory missing: {template_dir}", file=sys.stderr)
        return 2

    target.mkdir(parents=True)
    today = dt.date.today().isoformat()
    replacements = {
        "{{PROJECT_NAME}}": args.name,
        "{{DOMAIN}}": args.domain,
        "{{DATE}}": today,
    }

    for source in sorted(template_dir.iterdir()):
        if not source.is_file():
            continue
        destination = target / source.name
        if source.suffix == ".md":
            content = source.read_text(encoding="utf-8")
            for old, new in replacements.items():
                content = content.replace(old, new)
            destination.write_text(content, encoding="utf-8")
        else:
            shutil.copy2(source, destination)

    config = {
        "schemaVersion": 1,
        "project": {
            "name": args.name,
            "slug": slug,
            "domain": args.domain,
            "owner": args.owner,
            "platform": args.platform,
            "createdAt": today,
        },
        "sources": {
            "ticketUrl": "",
            "wireframeTool": "",
            "wireframeArchive": "",
            "wireframeIndex": "",
            "wireframeUrl": "",
            "figmaTargetUrl": "",
            "designSystemUrl": DEFAULT_DESIGN_SYSTEM_URL,
            "uxdReferenceUrls": [],
        },
        "designSystem": {
            "figmaMode": "free-local-kit",
            "kitVersion": "",
            "kitSource": "",
            "componentManifest": "",
            "componentCatalog": "",
            "componentCatalogVersion": 2,
            "componentCatalogScannedAt": "",
            "designMd": "",
            "localBridge": {
                "mode": "auto-option-board",
                "specVersion": 2,
                "cacheMode": "scan-once-resolve-on-demand",
                "specPath": "",
            },
            "componentLibraries": [],
            "iconLibraries": [],
            "illustrationLibraries": [],
            "forbiddenLibraries": [],
            "policy": "approved-kit-or-published-library-only",
        },
        "workflow": {
            "currentStage": STAGES[0],
            "minimumOptionsPerScreen": 2,
            "maximumScreensPerBatch": 4,
            "contextMode": "stage-minimal",
            "track": "hybrid",
            "wireframeHandoff": "zip-first",
        },
        "approvals": {
            "canonicalWireframe": "PENDING",
            "designOptions": "PENDING",
            "productionQA": "PENDING",
            "handoff": "PENDING",
        },
    }
    (target / "project.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
