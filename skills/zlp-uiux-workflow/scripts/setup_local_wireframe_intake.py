#!/usr/bin/env python3
"""Print or apply the Local Wireframe Intake MCP setup command."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


SERVER = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "local-wireframe-intake"
    / "server.mjs"
)
SERVER_NAME = "zlp-local-wireframe-intake"
STATE_DIR = Path.home() / ".zlp-uiux-workflow" / "runtime" / "state"


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description=(
            "Set up the loopback-only MCP server used by ZaloPay PO UIUX Bridge."
        )
    )
    result.add_argument(
        "--client",
        choices=("codex", "claude", "print"),
        default="print",
        help="Target client. 'print' makes no changes.",
    )
    result.add_argument(
        "--apply",
        action="store_true",
        help="Run the client CLI after showing the exact command.",
    )
    return result


def command_for(client: str, executable: str) -> list[str]:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Không tìm thấy Node.js trong PATH (cần Node 18+).")
    if client == "codex":
        return [
            executable,
            "mcp",
            "add",
            SERVER_NAME,
            "--",
            node,
            str(SERVER),
            "--state-dir",
            str(STATE_DIR),
        ]
    if client == "claude":
        return [
            executable,
            "mcp",
            "add",
            SERVER_NAME,
            "--scope",
            "user",
            "--",
            node,
            str(SERVER),
            "--state-dir",
            str(STATE_DIR),
        ]
    return [node, str(SERVER), "--state-dir", str(STATE_DIR)]


def checked_node() -> str:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Không tìm thấy Node.js trong PATH (cần Node 18+).")
    completed = subprocess.run(
        [node, "--version"],
        check=False,
        capture_output=True,
        text=True,
    )
    try:
        major = int(completed.stdout.strip().lstrip("v").split(".", 1)[0])
    except (TypeError, ValueError):
        raise RuntimeError("Không đọc được Node.js version.")
    if completed.returncode or major < 18:
        raise RuntimeError("Local Intake cần Node.js 18+.")
    return node


def main() -> int:
    args = parser().parse_args()
    if not SERVER.is_file():
        print(f"ERROR: Không tìm thấy server: {SERVER}", file=sys.stderr)
        return 2

    try:
        checked_node()
    except RuntimeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    if args.client == "print":
        output = {
            "server": SERVER_NAME,
            "transport": "stdio",
            "httpIntake": "http://127.0.0.1:3847",
            "commands": {
                "codex": command_for("codex", "codex"),
                "claude": command_for("claude", "claude"),
            },
            "willApply": False,
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    else:
        executable = shutil.which(args.client)
        if not executable:
            print(
                f"ERROR: Không tìm thấy CLI '{args.client}' trong PATH.",
                file=sys.stderr,
            )
            return 2
        command = command_for(args.client, executable)

    print(
        json.dumps(
            {
                "server": SERVER_NAME,
                "transport": "stdio",
                "httpIntake": "http://127.0.0.1:3847",
                "command": command,
                "willApply": bool(args.apply and args.client != "print"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    if not args.apply:
        return 0

    completed = subprocess.run(command, check=False)
    if completed.returncode:
        print(
            f"ERROR: {args.client} MCP setup thất bại ({completed.returncode}).",
            file=sys.stderr,
        )
        return completed.returncode
    print("OK: MCP đã được khai báo. Restart Codex/Claude Code trước khi test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
