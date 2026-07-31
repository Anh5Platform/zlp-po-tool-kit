#!/usr/bin/env python3
"""Prepare the local ZaloPay UIUX runtime with one explicit approval."""

from __future__ import annotations

import argparse
import html
import json
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ROOT = SKILL_ROOT.parent
SOURCE_BRIDGE = SKILL_ROOT / "assets" / "figma-local-bridge"
SOURCE_INTAKE = SKILL_ROOT / "assets" / "local-wireframe-intake" / "server.mjs"
IMPORT_BRIDGE_GUIDE = (
    SKILL_ROOT
    / "assets"
    / "onboarding"
    / "import-bridge-plugin-menu.png"
)
SERVER_NAME = "zlp-local-wireframe-intake"
DESIGN_SYSTEM_URL = (
    "https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/"
    "Design-Systems-Zalopay-2.0"
)
STITCH_URL = "https://stitch.withgoogle.com/"
APPLE_FONTS_URL = "https://developer.apple.com/fonts/"
WINDOWS_FONTS_URL = (
    "https://support.microsoft.com/en-us/windows/experience/"
    "personalization/manage-fonts-in-windows"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--client",
        choices=("auto", "codex", "claude", "none"),
        default="auto",
        help="AI client whose MCP configuration should be prepared.",
    )
    parser.add_argument(
        "--enable-live-sync-mcp",
        action="store_true",
        help="Also register the optional Local Intake MCP for live Figma sync.",
    )
    parser.add_argument(
        "--skip-local-relay",
        action="store_true",
        help="Do not start the default localhost relay (mainly for tests).",
    )
    parser.add_argument(
        "--install-dir",
        default=str(Path.home() / ".zlp-uiux-workflow" / "runtime"),
        help="Stable local runtime directory.",
    )
    parser.add_argument(
        "--visible-bridge-dir",
        help=(
            "User-visible Bridge plugin directory. Defaults to "
            "'ZaloPay UIUX Bridge Plugin' on the Desktop."
        ),
    )
    parser.add_argument(
        "--codex-skills-dir",
        default=str(Path.home() / ".codex" / "skills"),
        help="Codex user skills directory.",
    )
    parser.add_argument(
        "--claude-skills-dir",
        default=str(Path.home() / ".claude" / "skills"),
        help="Claude user skills directory.",
    )
    parser.add_argument(
        "--kit-path",
        help="Optional approved .fig Prototype Kit to reveal after setup.",
    )
    parser.add_argument(
        "--host-platform",
        choices=("auto", "macos", "windows"),
        default="auto",
        help=(
            "PO host platform for font guidance. Use macos/windows when the "
            "agent runtime runs in a Linux container."
        ),
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Copy runtime files and update the selected client's MCP entry.",
    )
    parser.add_argument(
        "--readiness-confirmed",
        action="store_true",
        help=(
            "Confirm the PO duplicated the canonical Design System in Figma "
            "Web before applying setup."
        ),
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="On macOS, reveal the Bridge manifest and optional kit in Finder.",
    )
    return parser.parse_args()


def bundled_kit() -> Path | None:
    candidates = sorted((PACKAGE_ROOT / "payload").glob("*.fig"))
    return candidates[0].resolve() if len(candidates) == 1 else None


def node_runtime() -> tuple[str | None, str]:
    node = shutil.which("node")
    if not node:
        return None, "MISSING"
    completed = subprocess.run(
        [node, "--version"],
        check=False,
        capture_output=True,
        text=True,
    )
    try:
        major = int(completed.stdout.strip().lstrip("v").split(".", 1)[0])
    except (TypeError, ValueError):
        return node, "INVALID"
    return node, "READY" if completed.returncode == 0 and major >= 18 else "TOO_OLD"


def detect_client(requested: str) -> tuple[str, str | None]:
    if requested == "none":
        return "none", None
    if requested != "auto":
        return requested, shutil.which(requested)
    for name in ("codex", "claude"):
        executable = shutil.which(name)
        if executable:
            return name, executable
    return "none", None


def mcp_add_command(
    client: str,
    executable: str,
    node: str,
    server: Path,
    state_dir: Path,
) -> list[str]:
    if client == "codex":
        return [
            executable,
            "mcp",
            "add",
            SERVER_NAME,
            "--",
            node,
            str(server),
            "--state-dir",
            str(state_dir),
        ]
    return [
        executable,
        "mcp",
        "add",
        SERVER_NAME,
        "--scope",
        "user",
        "--",
        node,
        str(server),
        "--state-dir",
        str(state_dir),
    ]


def mcp_remove_command(client: str, executable: str) -> list[str]:
    return [executable, "mcp", "remove", SERVER_NAME]


def run_quiet(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, capture_output=True, text=True)


def relay_ready() -> bool:
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:3847/status", timeout=0.5
        ) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def start_local_relay(node: str, server: Path, state_dir: Path) -> str:
    if relay_ready():
        return "READY_EXISTING"
    state_dir.mkdir(parents=True, exist_ok=True)
    log_path = state_dir / "local-relay.log"
    log_handle = log_path.open("ab")
    command = [
        node,
        str(server),
        "--state-dir",
        str(state_dir),
        "--http-only",
    ]
    kwargs: dict[str, object] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": log_handle,
    }
    if platform.system() == "Windows":
        kwargs["creationflags"] = (
            subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.DETACHED_PROCESS
        )
    else:
        kwargs["start_new_session"] = True
    process = subprocess.Popen(command, **kwargs)
    log_handle.close()
    for _ in range(30):
        if relay_ready():
            (state_dir / "local-relay.pid").write_text(
                f"{process.pid}\n", encoding="utf-8"
            )
            return "STARTED"
        if process.poll() is not None:
            return "FAILED"
        time.sleep(0.1)
    return "FAILED"


def reveal(path: Path) -> bool:
    if platform.system() != "Darwin" or not shutil.which("open"):
        return False
    return subprocess.run(["open", "-R", str(path)], check=False).returncode == 0


def sf_pro_display_status() -> dict[str, object]:
    if platform.system() != "Darwin":
        return {
            "status": "VERIFY_IN_FIGMA",
            "family": "SF Pro Display",
            "evidence": [],
        }
    roots = [
        Path.home() / "Library" / "Fonts",
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
    ]
    files = []
    for root in roots:
        if root.is_dir():
            files.extend(path for path in root.glob("*") if path.is_file())
    normalized = {path.name.upper(): str(path) for path in files}
    required = ("REGULAR", "MEDIUM", "BOLD")
    evidence = [
        value
        for name, value in normalized.items()
        if "SFPRODISPLAY" in name and any(weight in name for weight in required)
    ]
    found = {
        weight: any(
            "SFPRODISPLAY" in name and weight in name for name in normalized
        )
        for weight in required
    }
    return {
        "status": "READY" if all(found.values()) else "ACTION_REQUIRED",
        "family": "SF Pro Display",
        "requiredWeights": list(required),
        "foundWeights": [weight for weight, present in found.items() if present],
        "evidence": evidence,
        "officialDownload": "https://developer.apple.com/fonts/",
    }


def font_setup_cta(host_platform: str = "auto") -> dict[str, object]:
    system = platform.system()
    resolved = (
        host_platform
        if host_platform != "auto"
        else "macos"
        if system == "Darwin"
        else "windows"
        if system == "Windows"
        else "unknown"
    )
    if resolved == "macos":
        return {
            "platform": "macOS",
            "requiresUserPlatformChoice": False,
            "steps": [
                "Mở Apple Fonts.",
                "Bấm Download SF Pro.",
                "Mở file tải về và bấm Install.",
                "Nhắn “Đã cài font”.",
            ],
            "links": [{"label": "Mở Apple Fonts", "url": APPLE_FONTS_URL}],
        }
    if resolved == "windows":
        return {
            "platform": "Windows",
            "requiresUserPlatformChoice": False,
            "steps": [
                "Mở Apple Fonts và tải SF Pro.",
                "Mở gói tải về và lấy các file SF Pro Display .otf.",
                (
                    "Chọn Regular, Medium và Bold; bấm chuột phải rồi chọn "
                    "Install for all users."
                ),
                "Mở Settings → Personalization → Fonts và tìm SF Pro Display.",
                "Nhắn “Đã cài font”.",
            ],
            "links": [
                {"label": "Mở Apple Fonts", "url": APPLE_FONTS_URL},
                {
                    "label": "Mở Windows Fonts",
                    "url": WINDOWS_FONTS_URL,
                },
            ],
        }
    return {
        "platform": "NEEDS_CONFIRMATION",
        "requiresUserPlatformChoice": True,
        "question": "Bạn đang dùng macOS hay Windows?",
        "steps": [],
        "links": [],
    }


def install_skill_copy(destination: Path) -> str:
    source = SKILL_ROOT.resolve()
    destination = destination.expanduser().resolve()
    if source == destination:
        return "ALREADY_INSTALLED"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )
    return "INSTALLED"


def setup_report(
    report_path: Path,
    manifest: Path,
    kit_path: Path | None,
    font_status: dict[str, object],
    font_cta: dict[str, object],
    mcp_status: str,
) -> None:
    kit_text = (
        "Kit bundled and opened: "
        f'<a href="{kit_path.as_uri()}"><code>'
        f"{html.escape(str(kit_path))}</code></a>"
        if kit_path
        else (
            f'<a href="{DESIGN_SYSTEM_URL}">Mở Design System</a> → '
            "Duplicate to Drafts."
        )
    )
    font_ready = font_status.get("status") == "READY"
    font_links = " · ".join(
        f'<a href="{html.escape(str(item["url"]))}">'
        f'{html.escape(str(item["label"]))}</a>'
        for item in font_cta["links"]
    )
    font_steps = "".join(
        f"<li>{html.escape(str(step))}</li>" for step in font_cta["steps"]
    )
    if font_ready:
        font_text = "<strong>SF Pro Display: READY</strong>"
    elif font_cta.get("requiresUserPlatformChoice"):
        font_text = (
            f"<strong>{html.escape(str(font_cta['question']))}</strong>"
        )
    else:
        font_text = (
            f"<strong>{html.escape(str(font_cta['platform']))}</strong>"
            f"<ol>{font_steps}</ol><p>{font_links}</p>"
        )
    document = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ZaloPay UIUX Setup</title>
<style>
body{{font-family:Arial,sans-serif;background:#f4f7fb;color:#0b1f33;margin:0}}
main{{max-width:920px;margin:40px auto;padding:0 24px 56px}}
.card{{background:white;border:1px solid #d7e1ec;border-radius:16px;padding:22px;margin:16px 0}}
.badge{{display:inline-block;background:#fff3cd;padding:7px 12px;border-radius:999px;font-weight:700}}
.ok{{color:#087a4b}} .warn{{color:#9a5b00}} code{{word-break:break-all}}
a{{color:#075fe4}} li{{margin:12px 0;line-height:1.5}}
</style>
</head>
<body><main>
<h1>ZaloPay UIUX — setup đang tiếp tục trong chat</h1>
<p class="badge">INSTALLATION STATUS: MANUAL CONFIRMATION REQUIRED</p>
<section class="card">
<h2>Quay lại Codex/Claude Code</h2>
<p>Tiếp tục CTA đang hiển thị trong chat. Agent sẽ đưa từng thao tác một và
chờ xác nhận trước khi sang bước kế tiếp.</p>
<p>MCP: <strong>{html.escape(mcp_status)}</strong>.</p>
<p>Bridge manifest đã chuẩn bị tại:<br>
<code>{html.escape(str(manifest))}</code></p>
</section>
</main></body></html>"""
    report_path.write_text(document, encoding="utf-8")


def main() -> int:
    args = parse_args()
    install_dir = Path(args.install_dir).expanduser().resolve()
    runtime_bridge_dir = install_dir / "figma-local-bridge"
    visible_bridge_dir = (
        Path(args.visible_bridge_dir).expanduser().resolve()
        if args.visible_bridge_dir
        else (Path.home() / "Desktop" / "ZaloPay UIUX Bridge Plugin").resolve()
    )
    intake_server = install_dir / "local-wireframe-intake" / "server.mjs"
    state_dir = install_dir / "state"
    runtime_manifest = runtime_bridge_dir / "manifest.json"
    manifest = visible_bridge_dir / "manifest.json"
    kit_path = (
        Path(args.kit_path).expanduser().resolve()
        if args.kit_path
        else bundled_kit()
    )
    portable_bundle = (PACKAGE_ROOT / "INSTALL.json").is_file()

    errors: list[str] = []
    warnings: list[str] = []
    if not SOURCE_BRIDGE.is_dir():
        errors.append(f"Bundled Bridge missing: {SOURCE_BRIDGE}")
    if not SOURCE_INTAKE.is_file():
        errors.append(f"Bundled Local Intake missing: {SOURCE_INTAKE}")
    if not IMPORT_BRIDGE_GUIDE.is_file():
        errors.append(f"Import Bridge guide missing: {IMPORT_BRIDGE_GUIDE}")
    if kit_path and (not kit_path.is_file() or kit_path.suffix.lower() != ".fig"):
        errors.append("--kit-path must point to an existing approved .fig file")
    node, node_status = node_runtime()
    if node_status != "READY":
        warnings.append(
            "Node.js 18+ unavailable; Fast Mode relay cannot start and Bridge "
            "will fall back to manual option-spec JSON"
        )

    client, executable = detect_client(args.client)
    if (
        args.enable_live_sync_mcp
        and args.client in {"codex", "claude"}
        and not executable
    ):
        errors.append(
            f"Could not find requested {args.client} CLI; use --client auto or "
            "--client none to install the ZIP-first runtime without MCP"
        )
    elif (
        args.enable_live_sync_mcp
        and args.client == "auto"
        and client == "none"
    ):
        warnings.append(
            "No Codex/Claude CLI found; ZIP-first workflow and Bridge remain "
            "available, optional Local Intake MCP will be skipped"
        )

    font_status = sf_pro_display_status()
    font_cta = font_setup_cta(args.host_platform)

    plan = {
        "status": (
            "BLOCKED"
            if errors
            else ("READY_TO_APPLY" if not args.apply else "APPLYING")
        ),
        "willApply": bool(args.apply),
        "client": client,
        "installDir": str(install_dir),
        "bridgeManifest": str(manifest),
        "visibleBridgeDir": str(visible_bridge_dir),
        "runtimeBridgeManifest": str(runtime_manifest),
        "importBridgeGuideImage": str(IMPORT_BRIDGE_GUIDE),
        "localIntakeServer": str(intake_server),
        "designSystemUrl": DESIGN_SYSTEM_URL,
        "kitPath": str(kit_path) if kit_path else "",
        "kitMode": (
            "BUNDLED_FIG" if kit_path else "DUPLICATE_CANONICAL_URL"
        ),
        "portableBundle": portable_bundle,
        "figmaBaseline": {
            "plan": "Starter",
            "requiredPages": [
                "00 — PO KIT",
                "01 — OPTIONS",
                "02 — CANONICAL & PROTOTYPE",
            ],
            "teamLibraryRequired": False,
            "devModeRequired": False,
        },
        "ahaMoment": {
            "required": True,
            "experience": "Simple sketch → ZaloPay Design System screen",
            "projectGate": "ahaDemo.status == COMPLETED",
        },
        "fontStatus": font_status,
        "platform": font_cta["platform"],
        "platformConfirmationRequired": font_cta[
            "requiresUserPlatformChoice"
        ],
        "readinessPreflight": {
            "status": (
                "CONFIRMED"
                if args.readiness_confirmed
                else "USER_CONFIRMATION_REQUIRED"
            ),
            "requiredBeforeApply": True,
            "presentation": "SEQUENTIAL_WIZARD",
            "showAllChecksAtOnce": False,
            "figmaDesktopRequiredAtStart": False,
            "checks": [
                {
                    "id": "DESIGN_SYSTEM_ACCESS",
                    "action": (
                        "Mở Design System trên web và chọn "
                        "Duplicate to Drafts."
                    ),
                    "url": DESIGN_SYSTEM_URL,
                },
            ],
            "deferredChecks": [
                "STITCH_ACCESS_AT_STAGE_2",
                "FONT_AUDIT_IN_COMPLETE_SETUP",
                "FIGMA_DESKTOP_AFTER_APPLY",
            ],
            "confirmationText": "Đã duplicate Design System.",
        },
        "onboardingWizard": {
            "mode": "ONE_CTA_PER_TURN",
            "currentStep": "DUPLICATE_DESIGN_SYSTEM",
            "doNotRenderChecklist": True,
            "figmaDesktopRequiredAtStart": False,
            "desktopStep": "OPEN_DUPLICATE_IN_DESKTOP_AFTER_APPLY",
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
                "Use native client controls only when actually available; "
                "otherwise render one Markdown CTA."
            ),
        },
        "actions": [
            "Install bundled Bridge and Local Intake into a stable local directory",
            "Copy the complete Bridge plugin to a visible Desktop folder",
            "Start the localhost Fast Mode relay",
            "Optionally register Local Intake MCP only for live-sync mode",
            "Install the workflow skill for Codex and Claude",
            "Reveal the Desktop Bridge manifest for the later Figma step",
        ],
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
        "errors": errors,
        "warnings": warnings,
    }
    if errors:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 2
    if not args.apply:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    if not args.readiness_confirmed:
        print(
            json.dumps(
                {
                    **plan,
                    "status": "READINESS_CONFIRMATION_REQUIRED",
                    "next": (
                        "After Design System duplicate is confirmed, rerun "
                        "with --readiness-confirmed."
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 3

    runtime_bridge_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        SOURCE_BRIDGE, runtime_bridge_dir, dirs_exist_ok=True
    )
    visible_bridge_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        SOURCE_BRIDGE, visible_bridge_dir, dirs_exist_ok=True
    )
    intake_server.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_INTAKE, intake_server)
    skill_installs = {
        "codex": install_skill_copy(
            Path(args.codex_skills_dir).expanduser() / "zlp-uiux-workflow"
        ),
        "claude": install_skill_copy(
            Path(args.claude_skills_dir).expanduser() / "zlp-uiux-workflow"
        ),
    }

    installed_kit = None
    if kit_path:
        installed_kit = install_dir / "kit" / "zlp-po-prototype-kit.fig"
        installed_kit.parent.mkdir(parents=True, exist_ok=True)
        if kit_path.resolve() != installed_kit.resolve():
            shutil.copy2(kit_path, installed_kit)

    mcp_status = "SKIPPED"
    relay_status = "SKIPPED"
    if node and node_status == "READY" and not args.skip_local_relay:
        relay_status = start_local_relay(node, intake_server, state_dir)

    if (
        args.enable_live_sync_mcp
        and client != "none"
        and executable
        and node
        and node_status == "READY"
    ):
        remove_result = run_quiet(mcp_remove_command(client, executable))
        add_result = run_quiet(
            mcp_add_command(
                client, executable, node, intake_server, state_dir
            )
        )
        if add_result.returncode:
            details = (add_result.stderr or add_result.stdout).strip()
            print(
                json.dumps(
                    {
                        **plan,
                        "status": "PARTIAL",
                        "mcpStatus": "FAILED",
                        "mcpError": details,
                        "previousEntryRemoveCode": remove_result.returncode,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return add_result.returncode or 1
        mcp_status = "CONFIGURED"
    elif not args.enable_live_sync_mcp:
        mcp_status = "OPTIONAL_NOT_CONFIGURED"
    elif node_status != "READY":
        mcp_status = "SKIPPED_NODE_OPTIONAL"
    elif client == "none":
        mcp_status = "SKIPPED_NO_CLIENT_CLI"

    revealed = False
    kit_revealed = False
    design_system_opened = False
    kit_opened = False
    report_opened = False
    report_path = install_dir / "setup-report.html"
    setup_report(
        report_path,
        manifest,
        installed_kit,
        font_status,
        font_cta,
        mcp_status,
    )
    if args.open:
        revealed = reveal(manifest)
        if installed_kit:
            kit_revealed = reveal(installed_kit)
            kit_opened = (
                platform.system() == "Darwin"
                and shutil.which("open") is not None
                and subprocess.run(
                    ["open", str(installed_kit)], check=False
                ).returncode
                == 0
            )

    installation_state = {
        "schemaVersion": 2,
        "status": "MANUAL_CONFIRMATION_REQUIRED",
        "bridge": "FILES_READY",
        "mcp": mcp_status,
        "localRelay": relay_status,
        "kit": (
            "OPENED"
            if kit_opened
            else "READY"
            if installed_kit
            else "DUPLICATE_REQUIRED"
        ),
        "font": font_status,
        "skillInstalls": skill_installs,
        "requiredCheck": (
            "Run Bridge Hoàn tất cài đặt, then call "
            "scripts/installation_status.py. Project work is blocked until "
            "READY."
        ),
    }
    state_path = install_dir / "install-state.json"
    state_path.write_text(
        json.dumps(installation_state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    result = {
        **plan,
        "status": "BOOTSTRAPPED",
        "mcpStatus": mcp_status,
        "localRelayStatus": relay_status,
        "bridgeStatus": "FILES_READY",
        "visibleBridgeDir": str(visible_bridge_dir),
        "skillInstalls": skill_installs,
        "manifestRevealed": revealed,
        "kitStatus": "PROVIDED" if installed_kit else "DUPLICATE_CANONICAL_DS",
        "kitRevealed": kit_revealed,
        "kitOpened": kit_opened,
        "designSystemOpened": design_system_opened,
        "fontStatus": font_status,
        "setupReport": str(report_path),
        "setupReportOpened": report_opened,
        "installationState": str(state_path),
        "restartRequired": False,
        "nextStep": {
            "id": "OPEN_DUPLICATE_IN_DESKTOP",
            "cta": "Trong bản duplicate chọn Open in desktop app.",
            "fallbackUrl": "https://www.figma.com/downloads/",
            "waitFor": "Đã mở bằng Figma Desktop",
        },
        "bridgeManifest": str(manifest),
        "importBridgeGuideImage": str(IMPORT_BRIDGE_GUIDE),
        "next": (
            "Show only nextStep. Wait for confirmation before showing the "
            "manifest-import CTA. Do not start a project until "
            "scripts/installation_status.py returns READY."
        ),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
