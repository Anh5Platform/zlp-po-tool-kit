#!/usr/bin/env python3
"""Offline tests for the Tableau MCP helper."""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import stat
import tarfile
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
    def test_bundled_image_contains_filter_and_crosstab_tools(self) -> None:
        archive = (
            MODULE_PATH.parent.parent
            / "assets"
            / "tableau-mcp-1.12.4-atlas-custom.docker.tar"
        )
        with tarfile.open(archive) as image:
            manifest_file = image.extractfile("manifest.json")
            self.assertIsNotNone(manifest_file)
            manifest = json.load(manifest_file)
            final_layer_file = image.extractfile(manifest[0]["Layers"][-1])
            self.assertIsNotNone(final_layer_file)
            with tarfile.open(fileobj=final_layer_file) as layer:
                source_map_file = layer.extractfile("app/build/index.js.map")
                self.assertIsNotNone(source_map_file)
                source_map = json.load(source_map_file)

        source = "\n".join(source_map["sourcesContent"])
        self.assertIn("name: 'export-view-crosstab'", source)
        self.assertIn("filters: viewFiltersSchema", source)
        self.assertIn("query[`vf_${field}`]", source)
        self.assertIn("worksheetName", source)
        self.assertIn("Tableau REST cannot select a hidden worksheet", source)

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
                profile="default",
                server="https://tableau.example.com",
                site="ExampleSite",
                pat_name="agent-token",
                atlas=False,
                port=3927,
                env_file=str(path),
                api_version="3.19",
                max_result_limit=1000,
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
                tool.client_config(
                    argparse.Namespace(profile="default", env_file=str(path))
                )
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
            profile="default",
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

    def test_profile_separates_config_container_port_and_client_name(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            tool.os.environ, {"XDG_CONFIG_HOME": directory}
        ):
            profile = "alice"
            self.assertEqual(
                tool.default_env_file(profile),
                Path(directory)
                / "tableau-mcp"
                / "profiles"
                / profile
                / "tableau.env",
            )
            self.assertEqual(
                tool.container_from_args(
                    argparse.Namespace(profile=profile, container=None)
                ),
                "tableau-mcp-alice",
            )
            self.assertEqual(tool.client_name_for_profile(profile), "tableau-alice")
            port = tool.default_port_for_profile(profile)
            self.assertGreaterEqual(port, 40000)
            self.assertLessEqual(port, 49999)
            for invalid in ("-alice", "two words", "../escape", "a" * 33):
                with self.subTest(invalid=invalid), self.assertRaises(
                    tool.ToolError
                ):
                    tool.validate_profile(invalid)

    def test_export_destination_rejects_repository_paths(self) -> None:
        output = Path.cwd() / "retrieved-tableau-data.csv"
        with self.assertRaises(tool.ToolError):
            tool.ensure_export_destination(str(output), force=False)

    def test_configure_atlas_prompts_for_pat_name_and_secret(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tableau.env"
            args = argparse.Namespace(
                profile="bob",
                server=None,
                site=None,
                pat_name=None,
                atlas=True,
                port=41001,
                env_file=str(path),
                api_version="3.19",
                max_result_limit=250,
                local_single_user=True,
                force=False,
            )
            with patch.object(tool.sys.stdin, "isatty", return_value=True), patch(
                "builtins.input", return_value="bob-token"
            ), patch.object(
                tool.getpass, "getpass", return_value="hidden-secret"
            ):
                tool.write_config(args)
            content = path.read_text(encoding="utf-8")
            self.assertIn(f"SERVER={tool.ATLAS_SERVER}", content)
            self.assertIn(f"SITE_NAME={tool.ATLAS_SITE}", content)
            self.assertIn("PAT_NAME=bob-token", content)
            self.assertIn("MAX_RESULT_LIMIT=250", content)

    def test_export_view_data_writes_protected_bounded_csv(self) -> None:
        class FakeResponse:
            def __init__(self, payload: bytes, headers: dict[str, str] | None = None):
                self.stream = io.BytesIO(payload)
                self.headers = headers or {}

            def read(self, size: int = -1) -> bytes:
                return self.stream.read(size)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env_file = root / "tableau.env"
            env_file.write_text(
                "\n".join(
                    (
                        "SERVER=https://tableau.example.com",
                        "SITE_NAME=ExampleSite",
                        "PAT_NAME=agent-token",
                        "PAT_VALUE=top-secret",
                        "TRANSPORT=http",
                        "PORT=4938",
                        "DANGEROUSLY_DISABLE_OAUTH=true",
                        "API_VERSION=3.19",
                    )
                ),
                encoding="utf-8",
            )
            output = root / "view.csv"
            sign_in = FakeResponse(
                json.dumps(
                    {
                        "credentials": {
                            "token": "session-token",
                            "site": {"id": "site-id"},
                        }
                    }
                ).encode("utf-8")
            )
            csv_payload = b"dimension,measure\nA,1\n"
            data = FakeResponse(
                csv_payload, {"Content-Length": str(len(csv_payload))}
            )
            sign_out = FakeResponse(b"")
            args = argparse.Namespace(
                profile="default",
                env_file=str(env_file),
                view_id="view-id",
                output=str(output),
                api_version=None,
                max_bytes=1024,
                timeout=5.0,
                force=False,
            )
            with patch.object(
                tool.urllib.request,
                "urlopen",
                side_effect=(sign_in, data, sign_out),
            ):
                tool.export_view_data(args)
            self.assertEqual(output.read_bytes(), csv_payload)
            if tool.os.name != "nt":
                self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)

    def test_export_view_data_rejects_declared_oversized_csv(self) -> None:
        class FakeResponse:
            def __init__(self, payload: bytes, headers: dict[str, str] | None = None):
                self.stream = io.BytesIO(payload)
                self.headers = headers or {}

            def read(self, size: int = -1) -> bytes:
                return self.stream.read(size)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env_file = root / "tableau.env"
            env_file.write_text(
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
            output = root / "oversized.csv"
            sign_in = FakeResponse(
                json.dumps(
                    {
                        "credentials": {
                            "token": "session-token",
                            "site": {"id": "site-id"},
                        }
                    }
                ).encode("utf-8")
            )
            oversized = FakeResponse(b"", {"Content-Length": "2048"})
            args = argparse.Namespace(
                profile="default",
                env_file=str(env_file),
                view_id="view-id",
                output=str(output),
                api_version=None,
                max_bytes=1024,
                timeout=5.0,
                force=False,
            )
            with patch.object(
                tool, "open_tableau_request", side_effect=(sign_in, oversized)
            ), patch.object(
                tool.urllib.request, "urlopen", return_value=FakeResponse(b"")
            ):
                with self.assertRaises(tool.ToolError):
                    tool.export_view_data(args)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
