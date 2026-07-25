#!/usr/bin/env python3
"""Create a non-destructive, canonical copy of a validated skill."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

ALLOWED_TOP_LEVEL_FILES = {"SKILL.md"}
ALLOWED_TOP_LEVEL_DIRS = {"agents", "assets", "references", "scripts"}


def copy_text_with_lf(source: Path, destination: Path) -> None:
    try:
        destination.write_text(source.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    except UnicodeDecodeError:
        shutil.copy2(source, destination)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.candidate.resolve()
    output = args.output.resolve()

    if not source.is_dir() or not (source / "SKILL.md").is_file():
        print("ERROR: candidate must be a skill directory containing SKILL.md", file=sys.stderr)
        return 2
    if output.exists():
        print(f"ERROR: output already exists: {output}", file=sys.stderr)
        return 2

    unsupported = [item.name for item in source.iterdir() if item.name not in ALLOWED_TOP_LEVEL_FILES | ALLOWED_TOP_LEVEL_DIRS]
    if unsupported:
        print(f"ERROR: unsupported top-level item(s): {', '.join(sorted(unsupported))}", file=sys.stderr)
        return 1

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / source.name
        staging.mkdir()
        for item in source.iterdir():
            target = staging / item.name
            if item.is_dir():
                shutil.copytree(item, target, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc"))
            else:
                copy_text_with_lf(item, target)
        shutil.move(str(staging), str(output))

    print(f"Created canonical staged copy: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
