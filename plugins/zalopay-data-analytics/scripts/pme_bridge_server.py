#!/usr/bin/env python3
"""MCP bridge that injects PME_TOKEN into remote kernel memory without exposing it."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from websocket import create_connection

from jupyter_runtime import (
    ACCESS_GUIDE_URL,
    JUPYTERHUB_BASE_URL,
    RuntimeErrorSafe,
    ensure_user_server,
    inject_pme,
    required_env,
)


mcp = FastMCP("zalopay-pme-bridge")


@mcp.tool()
def jupyter_readiness() -> str:
    """Verify token authentication and network access without returning credential values."""
    try:
        username = ensure_user_server(required_env("JUPYTERHUB_TOKEN"))
        required_env("PME_TOKEN")
        return f"READY: authenticated Jupyter user {username} at {JUPYTERHUB_BASE_URL}"
    except RuntimeErrorSafe as exc:
        return f"NOT_READY: {exc}. Access guide: {ACCESS_GUIDE_URL}"


@mcp.tool()
def inject_pme_token(kernel_id: str) -> str:
    """Inject the configured PME token into one approved kernel's process memory."""
    inject_pme(
        kernel_id,
        required_env("JUPYTERHUB_TOKEN"),
        required_env("PME_TOKEN"),
        create_connection,
    )
    return "READY: PME token injected into kernel memory; no credential value was returned."


if __name__ == "__main__":
    mcp.run()
