#!/usr/bin/env python3
"""Portable Fast Mode setup and Stitch ZIP ingestion tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parent


class BootstrapTest(unittest.TestCase):
    def test_apply_requires_design_system_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "bootstrap.py"),
                    "--client",
                    "none",
                    "--install-dir",
                    str(Path(temporary) / "runtime"),
                    "--skip-local-relay",
                    "--apply",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 3, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["status"], "READINESS_CONFIRMATION_REQUIRED")
            self.assertEqual(len(result["readinessPreflight"]["checks"]), 1)
            self.assertEqual(
                result["readinessPreflight"]["checks"][0]["id"],
                "DESIGN_SYSTEM_ACCESS",
            )
            self.assertIn(
                "FONT_AUDIT_IN_COMPLETE_SETUP",
                result["readinessPreflight"]["deferredChecks"],
            )
            self.assertTrue(result["onboardingWizard"]["doNotRenderChecklist"])

    def test_build_portable_bundle_encodes_fast_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "portable.zip"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "build_portable_bundle.py"),
                    "--output",
                    str(output),
                    "--release",
                    "test",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertNotIn(
                    "zlp-uiux-portable/payload/zlp-po-prototype-kit.fig",
                    names,
                )
                self.assertIn(
                    "zlp-uiux-portable/zlp-uiux-workflow/SKILL.md",
                    names,
                )
                self.assertIn(
                    (
                        "zlp-uiux-portable/zlp-uiux-workflow/scripts/"
                        "queue_option_spec.py"
                    ),
                    names,
                )
                self.assertIn(
                    (
                        "zlp-uiux-portable/zlp-uiux-workflow/assets/"
                        "onboarding/import-bridge-plugin-menu.png"
                    ),
                    names,
                )
                contract = json.loads(
                    archive.read("zlp-uiux-portable/INSTALL.json")
                )
                self.assertEqual(contract["schemaVersion"], 2)
                self.assertEqual(
                    contract["projectGate"],
                    "installation.status == READY",
                )
                self.assertEqual(
                    contract["kitSource"]["bridgeAction"],
                    "Hoàn tất cài đặt",
                )
                self.assertEqual(len(contract["readinessPreflight"]["checks"]), 1)
                self.assertFalse(
                    contract["readinessPreflight"][
                        "detectPlatformBeforeFontGuidance"
                    ]
                )
                steps = contract["onboardingWizard"]["steps"]
                self.assertEqual(
                    [step["id"] for step in steps],
                    [
                        "DUPLICATE_DESIGN_SYSTEM",
                        "APPLY_LOCAL_SETUP",
                        "OPEN_DUPLICATE_IN_DESKTOP",
                        "IMPORT_BRIDGE",
                        "COMPLETE_SETUP",
                    ],
                )
                import_step = steps[3]
                self.assertFalse(import_step["figmaMcpCanInstallLocalPlugin"])
                self.assertEqual(
                    import_step["visibleManifestDefault"],
                    "~/Desktop/ZaloPay UIUX Bridge Plugin/manifest.json",
                )
                self.assertTrue(import_step["visualRequiredInSameResponse"])
                fast = contract["projectFastMode"]
                self.assertFalse(fast["manualJsonRequired"])
                self.assertFalse(fast["wireframeUrlRequired"])
                self.assertEqual(
                    fast["poActions"],
                    [
                        "Tạo design options",
                        "Chọn đúng một option frame cho mỗi screen",
                        "Duyệt lựa chọn & tạo prototype",
                    ],
                )
                archive.extractall(root / "extracted")

            portable_root = root / "extracted" / "zlp-uiux-portable"
            preview = subprocess.run(
                [
                    sys.executable,
                    str(
                        portable_root
                        / "zlp-uiux-workflow"
                        / "scripts"
                        / "bootstrap.py"
                    ),
                    "--client",
                    "none",
                    "--install-dir",
                    str(root / "runtime"),
                    "--skip-local-relay",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(preview.returncode, 0, preview.stderr)
            plan = json.loads(preview.stdout)
            self.assertTrue(plan["portableBundle"])
            self.assertEqual(plan["kitMode"], "DUPLICATE_CANONICAL_URL")

    def test_bootstrap_installs_runtime_without_mcp_or_restart(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "bootstrap.py"),
                    "--client",
                    "none",
                    "--install-dir",
                    str(runtime),
                    "--visible-bridge-dir",
                    str(root / "Desktop" / "ZaloPay UIUX Bridge Plugin"),
                    "--codex-skills-dir",
                    str(root / "codex-skills"),
                    "--claude-skills-dir",
                    str(root / "claude-skills"),
                    "--skip-local-relay",
                    "--apply",
                    "--readiness-confirmed",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["status"], "BOOTSTRAPPED")
            self.assertEqual(result["mcpStatus"], "OPTIONAL_NOT_CONFIGURED")
            self.assertEqual(result["localRelayStatus"], "SKIPPED")
            self.assertFalse(result["restartRequired"])
            self.assertTrue(
                (runtime / "figma-local-bridge" / "manifest.json").is_file()
            )
            self.assertTrue(
                (
                    root
                    / "Desktop"
                    / "ZaloPay UIUX Bridge Plugin"
                    / "manifest.json"
                ).is_file()
            )

    def test_live_sync_mcp_is_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            binary_dir = root / "bin"
            binary_dir.mkdir()
            log = root / "cli.log"
            fake_codex = binary_dir / "codex"
            fake_codex.write_text(
                "#!/usr/bin/env python3\n"
                "import os, sys\n"
                "with open(os.environ['FAKE_CLI_LOG'], 'a', encoding='utf-8') as f:\n"
                "    f.write(' '.join(sys.argv[1:]) + '\\n')\n",
                encoding="utf-8",
            )
            fake_codex.chmod(0o755)
            environment = dict(os.environ)
            environment["FAKE_CLI_LOG"] = str(log)
            environment["PATH"] = (
                str(binary_dir) + os.pathsep + environment.get("PATH", "")
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "bootstrap.py"),
                    "--client",
                    "codex",
                    "--enable-live-sync-mcp",
                    "--skip-local-relay",
                    "--install-dir",
                    str(root / "runtime"),
                    "--visible-bridge-dir",
                    str(root / "Desktop" / "ZaloPay UIUX Bridge Plugin"),
                    "--codex-skills-dir",
                    str(root / "codex-skills"),
                    "--claude-skills-dir",
                    str(root / "claude-skills"),
                    "--apply",
                    "--readiness-confirmed",
                ],
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            commands = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                commands[0],
                "mcp remove zlp-local-wireframe-intake",
            )
            self.assertIn(
                "mcp add zlp-local-wireframe-intake --",
                commands[1],
            )


class WireframeZipTest(unittest.TestCase):
    def make_project(self, root: Path) -> Path:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "init_project.py"),
                "--name",
                "Portable test",
                "--domain",
                "Test domain",
                "--output",
                str(root),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return Path(completed.stdout.strip())

    def test_ingest_indexes_images_and_design_doc(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = self.make_project(root)
            archive = root / "wireframes.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("design.md", "# Static wireframes")
                bundle.writestr("screens/S01.png", b"\x89PNG\r\n\x1a\n")
                bundle.writestr("screens/S02-state.png", b"\x89PNG\r\n\x1a\n")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "ingest_wireframe_zip.py"),
                    str(archive),
                    "--project-dir",
                    str(project),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            index = json.loads(Path(completed.stdout.strip()).read_text())
            self.assertEqual(index["source"]["type"], "stitch-zip")
            self.assertEqual(index["imageCount"], 2)
            self.assertEqual(index["designDocuments"], ["design.md"])

    def test_ingest_blocks_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = self.make_project(root)
            archive = root / "unsafe.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("../escape.png", b"unsafe")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "ingest_wireframe_zip.py"),
                    str(archive),
                    "--project-dir",
                    str(project),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertIn("path traversal", completed.stderr)

    def test_ingest_reports_corrupted_zip_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = self.make_project(root)
            archive = root / "corrupted.zip"
            archive.write_bytes(b"not a zip")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "ingest_wireframe_zip.py"),
                    str(archive),
                    "--project-dir",
                    str(project),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertIn("corrupted ZIP", completed.stderr)
            self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
