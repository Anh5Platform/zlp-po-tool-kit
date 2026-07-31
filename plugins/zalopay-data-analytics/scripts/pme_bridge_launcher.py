#!/usr/bin/env python3
"""Launch the PME bridge with isolated runtime dependencies."""

from __future__ import annotations

import os
import shutil
import sys

from jupyter_runtime import RuntimeErrorSafe, required_env


def command(uvx: str) -> list[str]:
    return [
        uvx,
        "--with",
        "websocket-client",
        "--from",
        "mcp[cli]<2",
        "mcp",
        "run",
        "./scripts/pme_bridge_server.py",
    ]


def main() -> int:
    try:
        required_env("JUPYTERHUB_TOKEN")
        required_env("PME_TOKEN")
        uvx = shutil.which("uvx")
        if not uvx:
            raise RuntimeErrorSafe("uvx is required to launch the PME bridge.")
        os.execve(uvx, command(uvx), os.environ.copy())
    except RuntimeErrorSafe as exc:
        print(f"ZaloPay PME bridge setup error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
