"""Offline tests for fixed-host onboarding and secret-safe PME injection."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import jupyter_runtime as runtime  # noqa: E402


class Response:
    def __init__(self, payload=None):
        self.payload = payload or {"name": "analyst"}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class Socket:
    def __init__(self):
        self.sent = None
        self.closed = False

    def send(self, payload: str) -> None:
        self.sent = json.loads(payload)

    def recv(self) -> str:
        return json.dumps(
            {
                "parent_header": {"msg_id": self.sent["header"]["msg_id"]},
                "header": {"msg_type": "execute_reply"},
                "content": {"status": "ok"},
            }
        )

    def close(self) -> None:
        self.closed = True


class RuntimeTests(unittest.TestCase):
    def test_resolves_username_from_fixed_host(self) -> None:
        seen = {}

        def opener(request, timeout):
            seen["url"] = request.full_url
            seen["timeout"] = timeout
            return Response()

        self.assertEqual(runtime.resolve_username("secret", opener=opener), "analyst")
        self.assertEqual(seen["url"], "http://10.60.37.95:8000/hub/api/user")

    def test_starts_and_waits_for_user_server(self) -> None:
        responses = [
            Response({"name": "analyst", "servers": {}}),
            Response({}),
            Response({"name": "analyst", "servers": {"": {"ready": True}}}),
        ]
        seen = []

        def opener(request, timeout):
            seen.append((request.full_url, request.get_method(), timeout))
            return responses.pop(0)

        username = runtime.ensure_user_server(
            "secret", opener=opener, sleeper=lambda _seconds: None, attempts=1
        )
        self.assertEqual(username, "analyst")
        self.assertEqual(seen[1][1], "POST")
        self.assertTrue(seen[1][0].endswith("/hub/api/users/analyst/server"))

    def test_kernel_url_uses_resolved_user(self) -> None:
        url = runtime.kernel_channels_url("analyst", "kernel-1", "session-1")
        self.assertEqual(
            url,
            "ws://10.60.37.95:8000/user/analyst/api/kernels/kernel-1/channels"
            "?session_id=session-1",
        )

    def test_invalid_kernel_id_blocks(self) -> None:
        with self.assertRaises(runtime.RuntimeErrorSafe):
            runtime.kernel_channels_url("analyst", "../kernel", "session")

    def test_pme_injection_returns_no_secret(self) -> None:
        socket = Socket()
        original_resolver = runtime.resolve_username
        runtime.resolve_username = lambda _token: "analyst"
        try:
            runtime.inject_pme(
                "kernel-1",
                "jupyter-secret",
                "pme-secret",
                lambda *_args, **_kwargs: socket,
            )
        finally:
            runtime.resolve_username = original_resolver
        self.assertTrue(socket.closed)
        self.assertTrue(socket.sent["content"]["silent"])
        self.assertFalse(socket.sent["content"]["store_history"])
        self.assertIn("PME_TOKEN", socket.sent["content"]["code"])

    def test_access_guide_is_fixed(self) -> None:
        self.assertIn("User+access+Jupyter", runtime.ACCESS_GUIDE_URL)


if __name__ == "__main__":
    unittest.main()
