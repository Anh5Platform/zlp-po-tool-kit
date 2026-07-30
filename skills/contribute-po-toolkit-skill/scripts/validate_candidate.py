#!/usr/bin/env python3
"""Validate a candidate Agent Skill for safe contribution to this repository."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ALLOWED_TOP_LEVEL_FILES = {"SKILL.md"}
ALLOWED_TOP_LEVEL_DIRS = {"agents", "assets", "references", "scripts"}
SUSPICIOUS_FILENAMES = {
    ".env", ".env.local", ".npmrc", ".pypirc", "credentials", "credentials.json",
    "id_rsa", "id_ed25519", "service-account.json",
}
PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "generic secret assignment": re.compile(r"(?i)\b(?:api[_-]?key|secret|password|token)\b\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{12,}"),
    "private URL marker": re.compile(
        r"(?i)\b(?:local" r"host(?::\d+|/)|(?:inter" r"nal|stag" r"ing|cor" r"p)\.(?:local|com|net|org|io)\b)"
    ),
}
REVIEWED_BINARY_SHA256 = {
    "connect-tableau-data/assets/tableau-mcp-1.12.4-atlas-custom.docker.tar":
        "fa6cf94b815b16f9953eed80971cce0fe4e1ab721fac883fe8c279aebb853581",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reviewed_binary_status(root: Path, path: Path) -> bool | None:
    relative = Path(root.name) / path.relative_to(root)
    expected = REVIEWED_BINARY_SHA256.get(relative.as_posix())
    if expected is None:
        return None
    return sha256_file(path) == expected


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"WARNING: unreadable or binary file requires manual review: {path}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, help="Path to the candidate skill directory")
    root = parser.parse_args().candidate.resolve()
    errors = 0
    warnings = 0

    if not root.is_dir():
        print(f"ERROR: candidate directory does not exist: {root}")
        return 2
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", root.name) or len(root.name) > 64:
        print("ERROR: directory name must be 1–64 lowercase letters, digits, and hyphens, without consecutive hyphens")
        errors += 1

    skill_file = root / "SKILL.md"
    if not skill_file.is_file():
        print("ERROR: missing required SKILL.md")
        return 2

    for item in root.iterdir():
        if item.name not in ALLOWED_TOP_LEVEL_FILES | ALLOWED_TOP_LEVEL_DIRS:
            print(f"ERROR: unsupported top-level item: {item.name}")
            errors += 1

    skill_text = read_text(skill_file)
    if skill_text is None:
        return 2
    frontmatter = re.match(r"\A---\n(.*?)\n---\n", skill_text, re.DOTALL)
    if not frontmatter:
        print("ERROR: SKILL.md must start with YAML frontmatter")
        errors += 1
    else:
        metadata = frontmatter.group(1)
        name_match = re.search(r"^name:\s*([^\s#]+)\s*$", metadata, re.MULTILINE)
        description_match = re.search(r"^description:\s*(.+)\s*$", metadata, re.MULTILINE)
        if not name_match:
            print("ERROR: frontmatter is missing name")
            errors += 1
        elif name_match.group(1) != root.name:
            print(f"ERROR: frontmatter name must match directory name ({root.name})")
            errors += 1
        if not description_match or "TODO" in description_match.group(1):
            print("ERROR: frontmatter needs a complete description")
            errors += 1
        elif len(description_match.group(1)) > 1024:
            print("ERROR: frontmatter description must be 1–1024 characters")
            errors += 1

    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        relative = path.relative_to(root)
        if path.name in SUSPICIOUS_FILENAMES or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            print(f"ERROR: prohibited confidential file name or extension: {relative}")
            errors += 1
            continue
        reviewed_binary = reviewed_binary_status(root, path)
        if reviewed_binary is True:
            print(f"OK: reviewed binary SHA-256 matches: {relative}")
            continue
        if reviewed_binary is False:
            print(f"ERROR: reviewed binary SHA-256 mismatch: {relative}")
            errors += 1
            continue
        text = read_text(path)
        if text is None:
            warnings += 1
            continue
        for label, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                print(f"WARNING: possible {label} in {relative}:{line}; manually review before publishing")
                warnings += 1

    print(f"\nValidation complete: {errors} error(s), {warnings} warning(s).")
    if errors or warnings:
        print("Warnings are a publication gate until a human confirms they are safe.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
