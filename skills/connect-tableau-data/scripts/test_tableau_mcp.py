#!/usr/bin/env python3
"""Offline tests for the Tableau MCP helper."""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("tableau_mcp.py")
SPEC = importlib.util.spec_from_file_location("tableau_mcp", MODULE_PATH)
assert SPEC and SPEC.loader
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class TableauMcpTests(unittest.TestCase):
    def test_validate_server_requires_https_origin(self) -> None:
        self.assertEqual(
            tool.validate_server("https://tableau.example.com/"),
            "https://tableau.example.com",
        )
        for invalid in (
            "http://tableau.example.com",
            "https://user:secret@tableau.example.com",
            "https://tableau.example.com/path",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(tool.ToolError):
                tool.validate_server(invalid)

    def test_configure_writes_secret_without_printing_it(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tableau.env"
            args = argparse.Namespace(
                server="https://tableau.example.com",
                site="ExampleSite",
                pat_name="agent-token",
                port=3927,
                env_file=str(path),
                local_single_user=True,
                force=False,
            )
            stdout = io.StringIO()
            with patch.object(
                tool.getpass, "getpass", return_value="top-secret"
            ), patch.object(tool.os, "fchmod", None), redirect_stdout(stdout):
                tool.write_config(args)
            content = path.read_text(encoding="utf-8")
            self.assertIn("PAT_VALUE=top-secret", content)
            self.assertNotIn("top-secret", stdout.getvalue())
            if tool.os.name != "nt":
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_configure_requires_explicit_local_single_user_mode(self) -> None:
        args = argparse.Namespace(local_single_user=False)
        with self.assertRaises(tool.ToolError):
            tool.write_config(args)

    def test_client_config_contains_no_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tableau.env"
            path.write_text(
                "\n".join(
                    (
                        "SERVER=https://tableau.example.com",
                        "SITE_NAME=ExampleSite",
                        "PAT_NAME=agent-token",
                        "PAT_VALUE=top-secret",
                        "TRANSPORT=http",
                        "PORT=4938",
                        "DANGEROUSLY_DISABLE_OAUTH=true",
                    )
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                tool.client_config(argparse.Namespace(env_file=str(path)))
            payload = json.loads(stdout.getvalue())
            self.assertEqual(
                payload["mcpServers"]["tableau"]["url"],
                "http://127.0.0.1:4938/tableau-mcp",
            )
            self.assertNotIn("top-secret", stdout.getvalue())

    def test_deploy_is_loopback_only(self) -> None:
        config = {
            "SERVER": "https://tableau.example.com",
            "SITE_NAME": "ExampleSite",
            "PAT_NAME": "agent-token",
            "PAT_VALUE": "top-secret",
            "TRANSPORT": "http",
            "PORT": "3927",
            "DANGEROUSLY_DISABLE_OAUTH": "true",
        }
        args = argparse.Namespace(
            env_file="/safe/tableau.env",
            image="tableau-mcp:test",
            image_archive=None,
            container="tableau-mcp",
        )
        with patch.object(tool, "required_config", return_value=config), patch.object(
            tool, "image_exists", return_value=True
        ), patch.object(tool, "container_exists", return_value=False), patch.object(
            tool, "run_command"
        ) as run:
            tool.deploy(args)
        command = run.call_args.args[0]
        self.assertIn("127.0.0.1:3927:3927", command)
        self.assertNotIn("0.0.0.0:3927:3927", command)

    def test_preflight_without_docker_reports_safe_failure(self) -> None:
        args = argparse.Namespace(
            server="https://tableau.example.com",
            image=None,
            image_archive=None,
            env_file="/path/that/does/not/exist/tableau.env",
        )
        stdout = io.StringIO()
        with patch.object(tool.shutil, "which", return_value=None), redirect_stdout(
            stdout
        ):
            with self.assertRaises(tool.ToolError):
                tool.preflight(args)
        output = stdout.getvalue()
        self.assertIn("Docker executable was not found", output)
        self.assertIn("valid HTTPS origin", output)
        self.assertNotIn("PAT_VALUE", output)

    def test_preflight_accepts_archive_before_image_is_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "approved-image.tar"
            archive.write_bytes(b"test archive placeholder")
            args = argparse.Namespace(
                server=None,
                image="tableau-mcp:approved",
                image_archive=str(archive),
                env_file=str(Path(directory) / "missing.env"),
            )
            stdout = io.StringIO()
            completed = tool.subprocess.CompletedProcess(
                ["docker", "version"], returncode=0, stdout="", stderr=""
            )
            with patch.object(
                tool.shutil, "which", return_value="/usr/local/bin/docker"
            ), patch.object(
                tool, "run_command", return_value=completed
            ), patch.object(
                tool, "image_exists", return_value=False
            ), redirect_stdout(
                stdout
            ):
                tool.preflight(args)
            output = stdout.getvalue()
            self.assertIn("Image archive is readable", output)
            self.assertIn("supplied archive can be loaded", output)


if __name__ == "__main__":
    unittest.main()
