"""Shared runtime helpers for the ZaloPay Jupyter MCP processes."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


JUPYTERHUB_BASE_URL = "http://10.60.37.95:8000"
ACCESS_GUIDE_URL = (
    "https://confluence.zalopay.vn/pages/viewpage.action?"
    "spaceKey=DataServices&title=User+access+Jupyter"
)
KERNEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,200}$")


class RuntimeErrorSafe(RuntimeError):
    """A runtime error whose message never includes credential values."""


def required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeErrorSafe(f"Missing {name}; configure it in the plugin setup.")
    return value


def fetch_user(
    token: str,
    opener: Callable[..., Any] = urlopen,
    timeout: float = 10.0,
) -> dict[str, Any]:
    request = Request(
        f"{JUPYTERHUB_BASE_URL}/hub/api/user",
        headers={"Authorization": f"token {token}", "Accept": "application/json"},
    )
    try:
        with opener(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise RuntimeErrorSafe(
                "Jupyter token was rejected; refresh JUPYTERHUB_TOKEN."
            ) from exc
        raise RuntimeErrorSafe(f"JupyterHub returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeErrorSafe(
            f"Cannot reach ZaloPay JupyterHub. Request access via {ACCESS_GUIDE_URL}"
        ) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise RuntimeErrorSafe("JupyterHub returned an invalid user response.") from exc
    if not isinstance(payload, dict):
        raise RuntimeErrorSafe("JupyterHub returned an invalid user response.")
    return payload


def resolve_username(
    token: str,
    opener: Callable[..., Any] = urlopen,
    timeout: float = 10.0,
) -> str:
    payload = fetch_user(token, opener=opener, timeout=timeout)
    username = payload.get("name")
    if not isinstance(username, str) or not username.strip():
        raise RuntimeErrorSafe("JupyterHub did not return an authenticated username.")
    return username.strip()


def server_ready(user: dict[str, Any]) -> bool:
    servers = user.get("servers")
    if not isinstance(servers, dict):
        return False
    default = servers.get("")
    return isinstance(default, dict) and default.get("ready") is True


def ensure_user_server(
    token: str,
    opener: Callable[..., Any] = urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    attempts: int = 30,
) -> str:
    user = fetch_user(token, opener=opener)
    username = user.get("name")
    if not isinstance(username, str) or not username.strip():
        raise RuntimeErrorSafe("JupyterHub did not return an authenticated username.")
    if server_ready(user):
        return username.strip()

    start = Request(
        f"{JUPYTERHUB_BASE_URL}/hub/api/users/{quote(username.strip(), safe='')}/server",
        data=b"",
        method="POST",
        headers={"Authorization": f"token {token}", "Accept": "application/json"},
    )
    try:
        with opener(start, timeout=10.0):
            pass
    except HTTPError as exc:
        if exc.code not in {400, 409}:
            if exc.code in {401, 403}:
                raise RuntimeErrorSafe(
                    "Jupyter token cannot start the user server; refresh its scopes."
                ) from exc
            raise RuntimeErrorSafe(f"JupyterHub could not start the user server (HTTP {exc.code}).")
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeErrorSafe(
            f"Cannot reach ZaloPay JupyterHub. Request access via {ACCESS_GUIDE_URL}"
        ) from exc

    for _ in range(attempts):
        sleeper(1.0)
        user = fetch_user(token, opener=opener)
        if server_ready(user):
            return username.strip()
    raise RuntimeErrorSafe("Jupyter user server did not become ready within 30 seconds.")


def user_server_url(username: str) -> str:
    return f"{JUPYTERHUB_BASE_URL}/user/{username}"


def kernel_channels_url(username: str, kernel_id: str, session_id: str) -> str:
    if not KERNEL_ID_PATTERN.fullmatch(kernel_id):
        raise RuntimeErrorSafe("Invalid kernel_id.")
    return (
        user_server_url(username).replace("http://", "ws://", 1)
        + f"/api/kernels/{kernel_id}/channels?session_id={session_id}"
    )


def pme_injection_message(pme_token: str, session_id: str) -> tuple[str, dict[str, Any]]:
    message_id = uuid.uuid4().hex
    code = (
        "import os as _zlp_os\n"
        f"_zlp_os.environ['PME_TOKEN'] = {pme_token!r}\n"
        "del _zlp_os"
    )
    return message_id, {
        "header": {
            "msg_id": message_id,
            "username": "zalopay-data-analytics",
            "session": session_id,
            "date": datetime.now(timezone.utc).isoformat(),
            "msg_type": "execute_request",
            "version": "5.3",
        },
        "parent_header": {},
        "metadata": {},
        "content": {
            "code": code,
            "silent": True,
            "store_history": False,
            "user_expressions": {},
            "allow_stdin": False,
            "stop_on_error": True,
        },
        "channel": "shell",
        "buffers": [],
    }


def inject_pme(
    kernel_id: str,
    jupyter_token: str,
    pme_token: str,
    websocket_factory: Callable[..., Any],
    timeout: float = 15.0,
) -> None:
    username = resolve_username(jupyter_token)
    session_id = uuid.uuid4().hex
    url = kernel_channels_url(username, kernel_id, session_id)
    message_id, payload = pme_injection_message(pme_token, session_id)
    try:
        socket = websocket_factory(
            url,
            header=[f"Authorization: token {jupyter_token}"],
            timeout=timeout,
        )
        try:
            socket.send(json.dumps(payload))
            while True:
                response = json.loads(socket.recv())
                parent = response.get("parent_header", {})
                header = response.get("header", {})
                if parent.get("msg_id") != message_id:
                    continue
                if header.get("msg_type") == "execute_reply":
                    if response.get("content", {}).get("status") != "ok":
                        raise RuntimeErrorSafe("Remote kernel rejected PME token injection.")
                    return
        finally:
            socket.close()
    except RuntimeErrorSafe:
        raise
    except Exception as exc:
        raise RuntimeErrorSafe("Could not inject PME token into the selected kernel.") from exc
