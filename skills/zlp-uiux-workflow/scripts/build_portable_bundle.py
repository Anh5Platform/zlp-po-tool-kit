#!/usr/bin/env python3
"""Build the single ZIP handed to a PO using the canonical Figma URL."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kit",
        help="Optional fallback approved local .fig PO Prototype Kit.",
    )
    parser.add_argument("--output", required=True, help="Output .zip path.")
    parser.add_argument(
        "--release",
        default=dt.date.today().isoformat(),
        help="Release label recorded in the bundle manifest.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing output ZIP.",
    )
    parser.add_argument(
        "--kit-note",
        default="Approved local Figma copy.",
        help="Provenance/completeness note recorded with the kit.",
    )
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_skill(destination: Path) -> None:
    shutil.copytree(
        SKILL_ROOT,
        destination,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )


def main() -> int:
    args = parse_args()
    kit = Path(args.kit).expanduser().resolve() if args.kit else None
    output = Path(args.output).expanduser().resolve()
    if kit and (not kit.is_file() or kit.suffix.lower() != ".fig"):
        raise SystemExit("ERROR: --kit must be an existing approved .fig file")
    if output.suffix.lower() != ".zip":
        raise SystemExit("ERROR: --output must end in .zip")
    if output.exists() and not args.force:
        raise SystemExit(f"ERROR: output already exists: {output}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="zlp-uiux-bundle-") as temporary:
        root = Path(temporary) / "zlp-uiux-portable"
        skill_target = root / "zlp-uiux-workflow"
        copy_skill(skill_target)
        kit_target = None
        if kit:
            payload = root / "payload"
            payload.mkdir(parents=True)
            kit_target = payload / "zlp-po-prototype-kit.fig"
            shutil.copy2(kit, kit_target)

        start_here = """# START HERE — ZaloPay UIUX portable setup

This is an installation bundle, not a project input.

Before asking the PO for a project name, idea, wireframe or Figma URL:

1. Extract this ZIP to a local working directory.
2. Read `zlp-uiux-workflow/SKILL.md`.
3. Run the setup preview:

   `python3 zlp-uiux-workflow/scripts/bootstrap.py --client auto`

4. Run `onboardingWizard` one step at a time. Never print a readiness list.
   Before each web step, try a browser tool that returns visible-tab evidence.
   A successful shell `open`, `start` or `xdg-open` exit code is not evidence
   that the PO can see a tab. If no tool can return the visible tab and current
   URL, render the Markdown hyperlink immediately. Never say `tab vừa mở` or
   `trang vừa mở` without that evidence. Start with the canonical Design System
   and show only the remaining CTA: choose Duplicate to Drafts. Wait for
   `Đã duplicate`.
5. Show one consolidated native approval, when available, for local runtime,
   Fast Mode relay and skill installation. Do not configure MCP by default.
6. After Design System duplicate confirmation and approval run:

   `python3 zlp-uiux-workflow/scripts/bootstrap.py --client auto --apply --open --readiness-confirmed`

7. Continue one CTA per message: Open in desktop app → import Bridge → click
   `Hoàn tất cài đặt`. That single Bridge action runs Setup 3-page, catalog
   scan, font audit and Aha demo. Bootstrap copies the
   complete plugin to `~/Desktop/ZaloPay UIUX Bridge Plugin`. If computer-use
   is available, request one approval and operate Figma Desktop to import it.
   Otherwise ask the PO to select only
   `Desktop/ZaloPay UIUX Bridge Plugin/manifest.json`. Never ask the PO to
   browse `.zlp-uiux-workflow/runtime`. Figma MCP and another plugin cannot
   install a local development plugin. Only show the Figma Desktop download
   CTA if Open in desktop app fails. Only if Bridge reports missing fonts,
   detect macOS/Windows and show the matching font CTA.
   On the import-manifest turn, render or attach
   `zlp-uiux-workflow/assets/onboarding/import-bridge-plugin-menu.png` in the
   same response before the CTA. Do not refer to the image unless it is
   actually visible or attached.
8. Do not enter a product project until installation status is `READY`.
9. Never ask the PO to build Bridge, find another kit, copy
   code, configure MCP manually or provide a wireframe URL during setup.
10. Never say “thẻ ở trên”, “ảnh hướng dẫn”, “file phía trên” or equivalent.
   Use a full Markdown hyperlink for web targets, an absolute local path in a
   code block for local targets, and one next CTA per response.
11. Do not claim to create custom native popups. Use native client controls
    only when actually available; otherwise use one Markdown CTA and wait.
12. Opening a URL is not evidence of login or completion. Wait for the PO's
    confirmation before advancing the wizard.

After installation is READY, use Fast Mode for every project:

1. The PO attaches the original Stitch ZIP and says `Tiếp tục`.
2. Ingest the ZIP, audit/freeze the current batch, build option-spec v2 and
   run `queue_option_spec.py`. Do not ask for a Stitch URL or manual JSON.
3. Ask the PO to click `Tạo design options`.
4. Ask the PO to select exactly one top-level option frame per screen.
5. Ask the PO to click `Duyệt lựa chọn & tạo prototype`.
"""
        (root / "START_HERE.md").write_text(start_here, encoding="utf-8")

        install_contract = {
            "schemaVersion": 2,
            "type": "zlp-uiux-portable-installation",
            "release": args.release,
            "skillPath": "zlp-uiux-workflow",
            "kitSource": {
                "mode": (
                    "BUNDLED_FALLBACK"
                    if kit_target
                    else "CANONICAL_URL_DUPLICATE"
                ),
                "url": (
                    "https://www.figma.com/design/"
                    "1GnppnFn5oz8OMn7N5SSTP/"
                    "Design-Systems-Zalopay-2.0?m=auto"
                ),
                "action": "Duplicate to Drafts",
                "bridgeAction": "Hoàn tất cài đặt",
            },
            "kitPath": (
                "payload/zlp-po-prototype-kit.fig" if kit_target else None
            ),
            "previewCommand": [
                "python3",
                "zlp-uiux-workflow/scripts/bootstrap.py",
                "--client",
                "auto",
            ],
            "applyCommand": [
                "python3",
                "zlp-uiux-workflow/scripts/bootstrap.py",
                "--client",
                "auto",
                "--apply",
                "--open",
                "--readiness-confirmed",
            ],
            "readinessPreflight": {
                "requiredBeforeApply": True,
                "instructionStyle": "CTA_ONLY",
                "presentation": "SEQUENTIAL_WIZARD",
                "showAllChecksAtOnce": False,
                "figmaDesktopRequiredAtStart": False,
                "detectPlatformBeforeFontGuidance": False,
                "platformDetectionFallback": {
                    "condition": "runtime platform is Linux or unknown",
                    "question": "Bạn đang dùng macOS hay Windows?",
                    "rerunArgument": "--host-platform macos|windows",
                },
                "confirmationText": "Đã duplicate Design System.",
                "checks": [
                    {
                        "id": "DESIGN_SYSTEM_ACCESS",
                        "url": (
                            "https://www.figma.com/design/"
                            "1GnppnFn5oz8OMn7N5SSTP/"
                            "Design-Systems-Zalopay-2.0?m=auto"
                        ),
                    },
                ],
                "deferredChecks": [
                    "STITCH_ACCESS_AT_STAGE_2",
                    "FONT_AUDIT_IN_COMPLETE_SETUP",
                    "FIGMA_DESKTOP_AFTER_APPLY",
                ],
            },
            "onboardingWizard": {
                "mode": "ONE_CTA_PER_TURN",
                "browserOpenPolicy": {
                    "order": [
                        "VERIFIED_INTERNAL_BROWSER",
                        "VERIFIED_HOST_BROWSER",
                        "MARKDOWN_LINK",
                    ],
                    "autoOpenWhenAvailable": True,
                    "visibleTabEvidenceRequired": True,
                    "shellOpenExitCodeIsEvidence": False,
                    "openIsNotCompletionEvidence": True,
                    "waitForUserConfirmation": True,
                },
                "nativeControlPolicy": (
                    "Use native client CTA/approval only when actually "
                    "available; otherwise render one Markdown CTA."
                ),
                "steps": [
                    {
                        "id": "DUPLICATE_DESIGN_SYSTEM",
                        "surface": "Figma Web",
                        "url": (
                            "https://www.figma.com/design/"
                            "1GnppnFn5oz8OMn7N5SSTP/"
                            "Design-Systems-Zalopay-2.0?m=auto"
                        ),
                        "cta": "Mở Design System và chọn Duplicate to Drafts",
                        "waitFor": "Đã duplicate",
                    },
                    {
                        "id": "APPLY_LOCAL_SETUP",
                        "surface": "Codex/Claude Code",
                        "cta": "Approve setup tự động",
                        "waitFor": "Tool result BOOTSTRAPPED",
                    },
                    {
                        "id": "OPEN_DUPLICATE_IN_DESKTOP",
                        "surface": "Figma Web",
                        "cta": "Open in desktop app",
                        "fallbackUrl": "https://www.figma.com/downloads/",
                        "waitFor": "Đã mở bằng Figma Desktop",
                    },
                    {
                        "id": "IMPORT_BRIDGE",
                        "surface": "Figma Desktop",
                        "cta": (
                            "Approve auto-import nếu computer-use khả dụng; "
                            "nếu không, chọn manifest từ Desktop"
                        ),
                        "automationOrder": [
                            "COMPUTER_USE_WITH_PO_APPROVAL",
                            "ONE_MANUAL_FIGMA_ACTION",
                        ],
                        "figmaMcpCanInstallLocalPlugin": False,
                        "visibleManifestDefault": (
                            "~/Desktop/ZaloPay UIUX Bridge Plugin/"
                            "manifest.json"
                        ),
                        "visualAsset": (
                            "zlp-uiux-workflow/assets/onboarding/"
                            "import-bridge-plugin-menu.png"
                        ),
                        "visualPlacement": "INLINE_BEFORE_CTA",
                        "visualRequiredInSameResponse": True,
                        "menuPath": (
                            "Plugins → Development → "
                            "Import plugin from manifest…"
                        ),
                        "waitFor": "Đã import Bridge",
                    },
                    {
                        "id": "COMPLETE_SETUP",
                        "surface": "Bridge",
                        "cta": "Hoàn tất cài đặt",
                        "runs": [
                            "SETUP_KIT_3_PAGE",
                            "SCAN_CATALOG",
                            "AUDIT_FONT",
                            "RUN_AHA",
                        ],
                        "waitFor": "installation READY",
                    },
                ],
            },
            "responseContract": {
                "oneNextAction": True,
                "showChecklist": False,
                "claimCustomPopup": False,
                "forbidDeicticReferences": [
                    "thẻ ở trên",
                    "ảnh hướng dẫn",
                    "file phía trên",
                    "artifact bên cạnh",
                    "tab vừa mở",
                    "trang vừa mở",
                ],
                "webTargetFormat": "full Markdown hyperlink",
                "localTargetFormat": "absolute path in a code block",
                "claimAttachmentOnlyWhenActuallyAttached": True,
                "openWebTargetsAutomaticallyWhenPossible": True,
                "browserFallbackOrder": [
                    "VERIFIED_INTERNAL_BROWSER",
                    "VERIFIED_HOST_BROWSER",
                    "MARKDOWN_LINK",
                ],
                "urlOpenDoesNotConfirmLoginOrAction": True,
                "visibleTabEvidenceRequiredBeforeClaimingOpened": True,
                "shellOpenExitCodeIsNotVisibleTabEvidence": True,
                "claimVisualOnlyWhenRenderedOrAttached": True,
            },
            "projectGate": "installation.status == READY",
            "projectFastMode": {
                "handoff": "ATTACHED_STITCH_ZIP",
                "agentRuns": [
                    "ingest_wireframe_zip.py",
                    "audit_and_freeze",
                    "build_option_spec_v2",
                    "queue_option_spec.py",
                ],
                "poActions": [
                    "Tạo design options",
                    "Chọn đúng một option frame cho mỗi screen",
                    "Duyệt lựa chọn & tạo prototype",
                ],
                "manualJsonRequired": False,
                "manualCatalogDownloadRequired": False,
                "wireframeUrlRequired": False,
                "prototypeBeforeApproval": False,
            },
            "ahaMoment": {
                "required": True,
                "experience": "Simple sketch → ZaloPay Design System screen",
                "action": "Bấm Hoàn tất cài đặt trong ZaloPay PO UIUX Bridge",
                "gate": "catalog.ahaDemo.status == COMPLETED",
            },
            "figmaBaseline": {
                "plan": "Starter",
                "requiredPages": [
                    "00 — PO KIT",
                    "01 — OPTIONS",
                    "02 — CANONICAL & PROTOTYPE",
                ],
                "pageCount": 3,
                "teamLibraryRequired": False,
                "devModeRequired": False,
            },
        }
        (root / "INSTALL.json").write_text(
            json.dumps(install_contract, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        manifest = {
            "schemaVersion": 2,
            "release": args.release,
            "createdAt": dt.datetime.now(dt.timezone.utc).isoformat(),
            "kitSource": {
                "mode": (
                    "BUNDLED_FALLBACK"
                    if kit_target
                    else "CANONICAL_URL_DUPLICATE"
                ),
                "url": (
                    "https://www.figma.com/design/"
                    "1GnppnFn5oz8OMn7N5SSTP/"
                    "Design-Systems-Zalopay-2.0?m=auto"
                ),
                "action": "Duplicate to Drafts",
                "starterContract": {
                    "status": "READY",
                    "pageCount": 3,
                    "requiredPages": [
                        "00 — PO KIT",
                        "01 — OPTIONS",
                        "02 — CANONICAL & PROTOTYPE",
                    ],
                    "verifiedBy": "ZaloPay PO UIUX Bridge starter audit",
                },
            },
            "fontPolicy": {
                "requiredFamily": "SF Pro Display",
                "bundled": False,
                "reason": (
                    "Font binaries are not redistributed. Installer verifies "
                    "availability before project work and links to Apple Fonts "
                    "when remediation is required."
                ),
            },
            "onboardingAssets": [
                {
                    "step": "IMPORT_BRIDGE",
                    "path": (
                        "zlp-uiux-workflow/assets/onboarding/"
                        "import-bridge-plugin-menu.png"
                    ),
                    "sha256": file_sha256(
                        skill_target
                        / "assets"
                        / "onboarding"
                        / "import-bridge-plugin-menu.png"
                    ),
                }
            ],
        }
        if kit_target:
            manifest["kitSource"].update(
                {
                    "path": str(kit_target.relative_to(root)),
                    "bytes": kit_target.stat().st_size,
                    "sha256": file_sha256(kit_target),
                    "note": args.kit_note,
                }
            )
        (root / "bundle-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        if output.exists():
            output.unlink()
        with zipfile.ZipFile(output, "w", allowZip64=True) as archive:
            for path in sorted(root.rglob("*")):
                if not path.is_file():
                    continue
                relative = Path(root.name) / path.relative_to(root)
                compression = (
                    zipfile.ZIP_STORED
                    if path.suffix.lower() == ".fig"
                    else zipfile.ZIP_DEFLATED
                )
                archive.write(path, relative.as_posix(), compress_type=compression)

    result = {
        "status": "BUNDLE_READY",
        "output": str(output),
        "bytes": output.stat().st_size,
        "sha256": file_sha256(output),
        "containsApprovedKit": bool(kit_target),
        "kitSource": (
            "BUNDLED_FALLBACK"
            if kit_target
            else "CANONICAL_URL_DUPLICATE"
        ),
        "next": "Attach this single ZIP to a filesystem-capable Claude/Codex session.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
