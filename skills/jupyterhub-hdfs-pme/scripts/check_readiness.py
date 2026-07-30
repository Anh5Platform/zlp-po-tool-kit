#!/usr/bin/env python3
"""Check private Jupyter and PME prerequisites without printing their values."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any


DEFAULT_CONFIG = Path("~/.config/zalopay/cluster.json").expanduser()
DEFAULT_SECRETS = Path("~/.config/zalopay/jupyterhub.env").expanduser()
REQUIRED_CONFIG = {
    "jupyterhub_base_url",
    "jupyter_token_help_url",
    "pme_token_help_url",
    "spark_home",
    "hadoop_conf_dir",
    "logical_hdfs_cluster",
    "kms_instance_url",
    "proxy_host",
    "proxy_port",
    "masking_jars",
    "yarn_queue",
    "s3a_region",
    "pme_secret_mode",
}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid configuration: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("configuration must be a JSON object")
    return value


def parse_env(path: Path) -> set[str]:
    keys: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if value.strip():
            keys.add(key.strip())
    return keys


def unsafe_mode(path: Path) -> bool:
    return bool(stat.S_IMODE(path.stat().st_mode) & 0o077)


def missing_config(config: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for key in sorted(REQUIRED_CONFIG):
        value = config.get(key)
        if value is None or value == "" or value == []:
            missing.append(key)
        elif isinstance(value, str) and value.strip().startswith("<"):
            missing.append(key)
    if config.get("pme_secret_mode") not in {"connector_env", "remote_secret_file"}:
        missing.append("pme_secret_mode(valid value)")
    if (
        config.get("pme_secret_mode") == "remote_secret_file"
        and not str(config.get("remote_pme_secret_file", "")).strip()
    ):
        missing.append("remote_pme_secret_file")
    return sorted(set(missing))


def readiness(config_path: Path, secret_path: Path) -> dict[str, Any]:
    if not config_path.is_file():
        return {
            "status": "NEED_CONFIGURATION",
            "ready": False,
            "next_action": "Create the private cluster configuration from the bundled example.",
        }
    try:
        config = load_json(config_path)
    except ValueError as exc:
        return {
            "status": "NEED_CONFIGURATION",
            "ready": False,
            "next_action": str(exc),
        }
    missing = missing_config(config)
    if missing:
        return {
            "status": "NEED_CONFIGURATION",
            "ready": False,
            "missing_fields": missing,
            "next_action": "Complete the named private configuration fields.",
        }
    if not secret_path.is_file():
        return {
            "status": "NEED_JUPYTER_TOKEN",
            "ready": False,
            "next_action": "Run configure_credentials.py --jupyter-only through a local terminal.",
        }
    if unsafe_mode(secret_path):
        return {
            "status": "BLOCKED_PERMISSIONS",
            "ready": False,
            "next_action": "Restrict the local credential file to mode 0600.",
        }
    keys = parse_env(secret_path)
    if "JUPYTERHUB_TOKEN" not in keys:
        return {
            "status": "NEED_JUPYTER_TOKEN",
            "ready": False,
            "next_action": "Refresh the Jupyter credential through the approved local helper.",
        }
    if config["pme_secret_mode"] == "connector_env":
        has_pme = bool({"PME_TOKEN", "ZLP_PME_TOKEN"} & keys) or bool(
            os.environ.get("PME_TOKEN") or os.environ.get("ZLP_PME_TOKEN")
        )
        if not has_pme:
            return {
                "status": "NEED_PME_TOKEN",
                "ready": False,
                "next_action": "Refresh the PME credential through the approved local helper.",
            }
        return {
            "status": "READY",
            "ready": True,
            "secret_mode": "connector_env",
            "next_action": "Restart the connector if it does not reload credentials dynamically.",
        }
    return {
        "status": "READY_REMOTE_CHECK_REQUIRED",
        "ready": False,
        "secret_mode": "remote_secret_file",
        "next_action": "Verify credential presence through the approved remote hidden-input flow.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--secrets", type=Path, default=DEFAULT_SECRETS)
    args = parser.parse_args(argv)
    report = readiness(args.config.expanduser(), args.secrets.expanduser())
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
