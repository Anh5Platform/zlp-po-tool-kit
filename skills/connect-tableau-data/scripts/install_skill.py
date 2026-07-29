#!/usr/bin/env python3
"""Install this portable skill into a user or agent skills directory."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


SKILL_NAME = "connect-tableau-data"


class InstallError(RuntimeError):
    pass


def default_target_dir() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    base = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
    return base / "skills"


def backup_existing(destination: Path) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = destination.with_name(f"{destination.name}.backup-{timestamp}")
    destination.rename(backup)
    return backup


def install(args: argparse.Namespace) -> None:
    source = Path(__file__).resolve().parents[1]
    target_dir = Path(args.target_dir).expanduser().resolve()
    destination = target_dir / SKILL_NAME
    mode = args.mode
    if mode == "auto":
        mode = "copy" if os.name == "nt" else "symlink"

    if destination.is_symlink() and destination.resolve() == source:
        print(f"Already installed: {destination} -> {source}")
        return

    backup = None
    if destination.exists() or destination.is_symlink():
        if not args.replace:
            raise InstallError(
                f"destination already exists: {destination}; use --replace to back it up"
            )
        backup = backup_existing(destination)

    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        if mode == "symlink":
            destination.symlink_to(source, target_is_directory=True)
        else:
            shutil.copytree(
                source,
                destination,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
            )
    except Exception:
        if backup and not destination.exists() and not destination.is_symlink():
            backup.rename(destination)
        raise

    print(f"Installed {SKILL_NAME}: {destination}")
    print(f"Mode: {mode}")
    if backup:
        print(f"Previous installation backed up: {backup}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-dir", default=str(default_target_dir()))
    parser.add_argument("--mode", choices=("auto", "symlink", "copy"), default="auto")
    parser.add_argument("--replace", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        install(build_parser().parse_args(argv))
        return 0
    except (InstallError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
