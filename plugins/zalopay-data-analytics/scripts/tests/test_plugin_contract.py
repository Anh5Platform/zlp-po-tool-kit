"""Structural tests for the distributable plugin."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[2]
REPOSITORY = PLUGIN.parents[1]


class PluginContractTests(unittest.TestCase):
    def test_exposes_exactly_four_public_skills(self) -> None:
        names = sorted(path.name for path in (PLUGIN / "skills").iterdir() if path.is_dir())
        self.assertEqual(
            names,
            [
                "build-datahub-catalog",
                "data-processing-helper",
                "datahub-explorer",
                "zalopay-data-analytics",
            ],
        )

    def test_manifest_declares_skills_and_mcp(self) -> None:
        manifest = json.loads(
            (PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["name"], "zalopay-data-analytics")
        self.assertEqual(manifest["skills"], "./skills/")
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")

    def test_repo_marketplace_exposes_the_plugin(self) -> None:
        marketplace = json.loads(
            (
                REPOSITORY / ".agents" / "plugins" / "marketplace.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(marketplace["name"], "zlp-po-tool-kit")
        entries = {
            entry["name"]: entry
            for entry in marketplace["plugins"]
            if isinstance(entry, dict) and "name" in entry
        }
        entry = entries["zalopay-data-analytics"]
        self.assertEqual(entry["source"]["source"], "local")
        self.assertEqual(
            entry["source"]["path"], "./plugins/zalopay-data-analytics"
        )
        self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
        self.assertEqual(entry["policy"]["authentication"], "ON_INSTALL")

    def test_standalone_compatibility_skills_are_not_bundled(self) -> None:
        names = {path.name for path in (PLUGIN / "skills").iterdir() if path.is_dir()}
        self.assertNotIn("jupyter-skill", names)
        self.assertNotIn("jupyterhub-hdfs-pme", names)

    def test_setup_requires_only_two_tokens(self) -> None:
        config = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))
        servers = config["mcpServers"]
        declared = set()
        for server in servers.values():
            declared.update(server.get("env_vars", []))
        self.assertEqual(declared, {"JUPYTERHUB_TOKEN", "PME_TOKEN"})

    def test_fixed_host_and_access_guide_are_bundled(self) -> None:
        runtime = (PLUGIN / "scripts" / "jupyter_runtime.py").read_text(encoding="utf-8")
        self.assertIn('JUPYTERHUB_BASE_URL = "http://10.60.37.95:8000"', runtime)
        self.assertIn("User+access+Jupyter", runtime)

    def test_helper_does_not_own_execution(self) -> None:
        helper = (
            PLUGIN / "skills" / "data-processing-helper" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("do not", helper.lower())
        self.assertIn("call MCP, Jupyter", helper)
        self.assertNotIn("Both app surfaces by default", helper)
        self.assertNotIn("self-contained interactive HTML", helper)

    def test_explorer_targets_orchestrator(self) -> None:
        explorer = (PLUGIN / "skills" / "datahub-explorer" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("zalopay-data-analytics", explorer)
        self.assertNotIn("Use `jupyter-skill` as the safety gate", explorer)


if __name__ == "__main__":
    unittest.main()
