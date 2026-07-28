#!/usr/bin/env python3
"""Offline tests for the portable Atlassian retrieval CLI."""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("atlassian.py")
SPEC = importlib.util.spec_from_file_location("atlassian_tool", MODULE_PATH)
assert SPEC and SPEC.loader
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class AtlassianToolTests(unittest.TestCase):
    def test_adf_to_text(self) -> None:
        value = {
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "Hello"}],
                },
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "World"}],
                },
            ],
        }
        self.assertEqual(tool.adf_to_text(value).strip(), "Hello\nWorld")

    def test_html_to_text(self) -> None:
        value = "<h2>Heading</h2><p>One&nbsp;two</p><ul><li>Three</li></ul>"
        self.assertEqual(tool.html_to_text(value), "Heading\n\nOne two\n\nThree")

    def test_escape_cql(self) -> None:
        self.assertEqual(tool.escape_cql('a "quote" \\ path'), 'a \\"quote\\" \\\\ path')

    def test_env_file_does_not_override_process(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "local-config"
            path.write_text("EXISTING=from-file\nNEW_VALUE='loaded'\n", encoding="utf-8")
            with patch.dict(os.environ, {"EXISTING": "from-process"}, clear=True):
                tool.load_env_file(str(path))
                self.assertEqual(os.environ["EXISTING"], "from-process")
                self.assertEqual(os.environ["NEW_VALUE"], "loaded")

    def test_default_env_file_is_current_directory_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local_file = root / ".env"
            local_file.write_text("LOCAL_ONLY=loaded\n", encoding="utf-8")
            with patch.object(tool.Path, "cwd", return_value=root):
                self.assertEqual(tool.resolve_env_file(None), str(local_file))
                self.assertEqual(
                    tool.resolve_env_file("chosen-config"), "chosen-config"
                )

    def test_jira_get_builds_encoded_read_only_request(self) -> None:
        payload = {
            "key": "PROJ-1",
            "fields": {
                "summary": "Test",
                "description": {"type": "doc", "content": []},
            },
        }
        args = argparse.Namespace(
            issue_key="PROJ-1", fields=None, timeout=30.0
        )
        with patch.dict(
            os.environ,
            {
                "JIRA_URL": "https://example.invalid",
                "JIRA_API_TOKEN": "local-value",
            },
            clear=True,
        ), patch.object(tool, "request_json", return_value=payload) as request:
            result = tool.jira_get(args)

        url, auth, timeout = request.call_args.args
        self.assertIn("/rest/api/2/issue/PROJ-1", url)
        self.assertTrue(auth.startswith("Bearer "))
        self.assertEqual(timeout, 30.0)
        self.assertEqual(result["source"], "jira")
        self.assertNotIn("local-value", json.dumps(result))

    def test_confluence_fetch_adds_plain_text(self) -> None:
        payload = {
            "id": "123",
            "title": "Page",
            "body": {"storage": {"value": "<p>Useful <b>evidence</b></p>"}},
            "_links": {"webui": "/spaces/P/pages/123"},
        }
        args = argparse.Namespace(page_id="123", timeout=30.0)
        with patch.dict(
            os.environ,
            {
                "CONFLUENCE_URL": "https://example.invalid/wiki",
                "CONFLUENCE_API_TOKEN": "local-value",
            },
            clear=True,
        ), patch.object(tool, "request_json", return_value=payload):
            result = tool.confluence_fetch(args)
        self.assertEqual(result["data"]["content_text"], "Useful evidence")
        self.assertEqual(
            result["data"]["web_url"],
            "https://example.invalid/wiki/spaces/P/pages/123",
        )

    def test_shared_atlassian_credential_is_not_a_fallback(self) -> None:
        args = argparse.Namespace(
            issue_key="PROJ-1", fields=None, timeout=30.0
        )
        with patch.dict(
            os.environ,
            {
                "ATLASSIAN_URL": "https://example.invalid",
                "ATLASSIAN_API_TOKEN": "unused",
            },
            clear=True,
        ):
            with self.assertRaises(tool.ToolError) as context:
                tool.jira_get(args)
        self.assertIn("JIRA_URL", str(context.exception))

    def test_cli_missing_configuration_is_safe(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch.object(
            tool.Path, "cwd", return_value=Path(directory)
        ), patch.dict(os.environ, {}, clear=True), redirect_stdout(
            stdout
        ), redirect_stderr(stderr):
            code = tool.main(["jira", "get", "PROJ-1"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("missing local configuration", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
