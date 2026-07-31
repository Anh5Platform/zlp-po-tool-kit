#!/usr/bin/env python3
"""Deterministic integration test for the bundled Local Wireframe Intake."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Tuple


SERVER = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "local-wireframe-intake"
    / "server.mjs"
)


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def http_json(
    url: str,
    *,
    method: str = "GET",
    payload: Optional[dict] = None,
    origin: Optional[str] = None,
) -> Tuple[int, dict]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if origin is not None:
        headers["Origin"] = origin
    request = urllib.request.Request(
        url, data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


class Rpc:
    def __init__(self, process: subprocess.Popen[str]) -> None:
        self.process = process
        self.next_id = 1

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        request_id = self.next_id
        self.next_id += 1
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        assert self.process.stdin is not None
        assert self.process.stdout is not None
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise AssertionError("MCP server đóng stdout trước khi trả response.")
        response = json.loads(line)
        assert response["id"] == request_id
        assert "error" not in response, response
        return response["result"]


def main() -> int:
    port = free_port()
    environment = os.environ.copy()
    environment["ZLP_WIREFRAME_INTAKE_PORT"] = str(port)
    temporary = tempfile.TemporaryDirectory()
    process = subprocess.Popen(
        ["node", str(SERVER), "--state-dir", temporary.name],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(40):
            try:
                status, body = http_json(f"{base}/status")
                if status == 200:
                    break
            except OSError:
                time.sleep(0.05)
        else:
            raise AssertionError("HTTP intake không start trong 2 giây.")

        assert body["status"] == "EMPTY"
        assert body["installation"]["status"] == "SETUP_REQUIRED"
        rpc = Rpc(process)
        initialized = rpc.call(
            "initialize", {"protocolVersion": "2025-06-18"}
        )
        assert initialized["serverInfo"]["name"] == "zlp-local-wireframe-intake"
        listed = rpc.call("tools/list")
        tool_names = {tool["name"] for tool in listed["tools"]}
        assert {
            "uiux_installation_status",
            "search_po_kit_catalog",
            "wireframe_intake_status",
            "list_wireframe_screens",
            "get_wireframe_screen_outline",
            "get_wireframe_screen_preview",
            "get_wireframe_state_family",
            "clear_wireframe_snapshot",
        } == tool_names

        install_status = rpc.call(
            "tools/call",
            {"name": "uiux_installation_status", "arguments": {}},
        )
        assert "SETUP_REQUIRED" in install_status["content"][0]["text"]
        catalog = {
            "catalogVersion": 2,
            "kitVersion": "2026.07",
            "fileName": "PO Prototype Kit",
            "generatedAt": "2026-07-31T00:00:00.000Z",
            "fontAudit": {
                "status": "READY",
                "required": ["SF Pro Display/Regular"],
                "missing": [],
            },
            "starterAudit": {
                "status": "READY",
                "pageCount": 3,
                "maxPages": 3,
                "requiredPages": [
                    "00 — PO KIT",
                    "01 — OPTIONS",
                    "02 — CANONICAL & PROTOTYPE",
                ],
                "missingPages": [],
                "extraPages": [],
            },
            "ahaDemo": {
                "status": "REQUIRED",
                "completedAt": None,
            },
            "componentSets": [
                {
                    "name": "Button/Large_48",
                    "componentProperties": {"States": {"type": "VARIANT"}},
                }
            ],
            "components": [],
            "textStyles": [{"name": "Paragraph/Regular"}],
            "paintStyles": [{"name": "Primary/V2 Blue"}],
            "effectStyles": [],
            "gridStyles": [],
        }
        catalog_status, catalog_result = http_json(
            f"{base}/catalog",
            method="POST",
            payload=catalog,
            origin="null",
        )
        assert catalog_status == 200
        assert catalog_result["installation"]["status"] == "AHA_REQUIRED"
        catalog["ahaDemo"] = {
            "status": "COMPLETED",
            "completedAt": "2026-07-31T00:01:00.000Z",
        }
        catalog_status, catalog_result = http_json(
            f"{base}/catalog",
            method="POST",
            payload=catalog,
            origin="null",
        )
        assert catalog_status == 200
        assert catalog_result["installation"]["status"] == "READY"
        ready = rpc.call(
            "tools/call",
            {"name": "uiux_installation_status", "arguments": {}},
        )
        assert '"status": "READY"' in ready["content"][0]["text"]
        search = rpc.call(
            "tools/call",
            {
                "name": "search_po_kit_catalog",
                "arguments": {"queries": ["button"], "limit": 5},
            },
        )
        assert "Button/Large_48" in search["content"][0]["text"]
        option_spec = {
            "version": 2,
            "project": "Fast mode test",
            "kitVersion": "2026.07",
            "screenGroups": [
                {
                    "screenId": "S01",
                    "screenName": "Intro",
                    "options": [
                        {
                            "optionId": "A",
                            "direction": "Faithful",
                            "width": 390,
                            "height": 844,
                            "children": [],
                        },
                        {
                            "optionId": "B",
                            "direction": "Alternative",
                            "width": 390,
                            "height": 844,
                            "children": [],
                        },
                    ],
                }
            ],
            "prototype": [],
        }
        queued_status, queued = http_json(
            f"{base}/option-spec",
            method="POST",
            payload=option_spec,
            origin="null",
        )
        assert queued_status == 200
        assert queued["status"] == "OPTION_SPEC_QUEUED"
        pending_status, pending = http_json(
            f"{base}/option-spec",
            origin="null",
        )
        assert pending_status == 200
        assert pending["project"] == "Fast mode test"
        cleared_status, cleared_pending = http_json(
            f"{base}/option-spec",
            method="DELETE",
            origin="null",
        )
        assert cleared_status == 200
        assert cleared_pending["status"] == "CLEARED"
        empty_status, _ = http_json(
            f"{base}/option-spec",
            origin="null",
        )
        assert empty_status == 404

        sample = {
            "version": 1,
            "source": {
                "fileName": "Clean-room test",
                "pageId": "1:1",
                "pageName": "Wireframes",
                "syncedAt": "2026-07-30T00:00:00.000Z",
            },
            "screens": [
                {
                    "screenId": "S01",
                    "nodeId": "2:1",
                    "name": "S01 — Intro",
                    "width": 390,
                    "height": 844,
                    "nodeCount": 2,
                    "textCount": 1,
                    "truncated": False,
                    "outline": {
                        "id": "2:1",
                        "name": "S01 — Intro",
                        "type": "FRAME",
                        "children": [
                            {
                                "id": "2:2",
                                "name": "Title",
                                "type": "TEXT",
                                "characters": "Prepare your application",
                            }
                        ],
                    },
                    "previewPngBase64": "iVBORw0KGgo=",
                }
            ],
        }

        rejected, _ = http_json(
            f"{base}/snapshot",
            method="POST",
            payload=sample,
            origin="https://example.com",
        )
        assert rejected == 403
        accepted, synced = http_json(
            f"{base}/snapshot",
            method="POST",
            payload=sample,
            origin="null",
        )
        assert accepted == 200
        assert synced["status"] == "SYNCED"

        screens = rpc.call(
            "tools/call",
            {"name": "list_wireframe_screens", "arguments": {}},
        )
        assert '"screenId": "S01"' in screens["content"][0]["text"]
        outline = rpc.call(
            "tools/call",
            {
                "name": "get_wireframe_screen_outline",
                "arguments": {"screenId": "S01"},
            },
        )
        assert "Prepare your application" in outline["content"][0]["text"]
        preview = rpc.call(
            "tools/call",
            {
                "name": "get_wireframe_screen_preview",
                "arguments": {"screenId": "S01"},
            },
        )
        assert preview["content"][1]["type"] == "image"
        family = rpc.call(
            "tools/call",
            {
                "name": "get_wireframe_state_family",
                "arguments": {"screenIds": ["S01"]},
            },
        )
        assert "Prepare your application" in family["content"][0]["text"]
        cleared = rpc.call(
            "tools/call",
            {"name": "clear_wireframe_snapshot", "arguments": {}},
        )
        assert "CLEARED" in cleared["content"][0]["text"]
        assert process.stdin is not None
        process.stdin.close()
        process.wait(timeout=2)
        assert process.returncode == 0
        print("PASS: Local Wireframe Intake protocol, sync, read and security tests.")
        return 0
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)
        if process.returncode not in (0, -15):
            assert process.stderr is not None
            print(process.stderr.read(), file=sys.stderr)
        temporary.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
