#!/usr/bin/env python3
"""Check portability and secret-safety constraints for this adapter."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIVATE_IPV4 = re.compile(
    r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"
)
LONG_HEX = re.compile(r"\b[0-9a-fA-F]{40,}\b")


def main() -> int:
    findings: list[str] = []
    files = [
        path
        for path in ROOT.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if PRIVATE_IPV4.search(text):
            findings.append(f"private IPv4 found in {path.relative_to(ROOT)}")
        if LONG_HEX.search(text) and "a" * 64 not in text:
            findings.append(f"long secret-like hexadecimal value in {path.relative_to(ROOT)}")
    skill_lines = (ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()
    if len(skill_lines) > 250:
        findings.append(f"SKILL.md exceeds 250 lines: {len(skill_lines)}")
    if findings:
        for item in findings:
            print("FAIL:", item)
        return 1
    print(f"PASS: scanned {len(files)} files; SKILL.md has {len(skill_lines)} lines")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
