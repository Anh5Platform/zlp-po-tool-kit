#!/usr/bin/env python3
"""Launch jupyter-mcp-server for the fixed ZaloPay JupyterHub."""

from __future__ import annotations

import os
import shutil
import sys

from jupyter_runtime import RuntimeErrorSafe, ensure_user_server, required_env, user_server_url


def command(uvx: str) -> list[str]:
    return [uvx, "--with", "mcp[cli]<2", "jupyter-mcp-server"]


def main() -> int:
    try:
        token = required_env("JUPYTERHUB_TOKEN")
        username = ensure_user_server(token)
        uvx = shutil.which("uvx")
        if not uvx:
            raise RuntimeErrorSafe("uvx is required to launch jupyter-mcp-server.")
        environment = os.environ.copy()
        environment["JUPYTER_URL"] = user_server_url(username)
        environment["JUPYTER_TOKEN"] = token
        os.execve(uvx, command(uvx), environment)
    except RuntimeErrorSafe as exc:
        print(f"ZaloPay Jupyter setup error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
