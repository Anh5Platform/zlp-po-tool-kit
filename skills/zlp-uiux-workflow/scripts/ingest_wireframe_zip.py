#!/usr/bin/env python3
"""Safely extract and index an attached Stitch wireframe ZIP."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath


MAX_FILES = 1000
MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024
MAX_FILE_BYTES = 150 * 1024 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
TEXT_SUFFIXES = {".md", ".txt", ".html", ".css", ".js", ".json"}
BLOCKED_SUFFIXES = {
    ".app",
    ".bat",
    ".cmd",
    ".com",
    ".dmg",
    ".exe",
    ".msi",
    ".pkg",
    ".ps1",
    ".sh",
}
ARCHIVE_SUFFIXES = {".zip", ".rar", ".7z", ".tar", ".gz"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Attached Stitch .zip file")
    parser.add_argument(
        "--project-dir",
        required=True,
        help="Workflow project directory containing project.json",
    )
    return parser.parse_args()


def safe_member(info: zipfile.ZipInfo) -> tuple[bool, str]:
    path = PurePosixPath(info.filename)
    if path.is_absolute() or ".." in path.parts:
        return False, "path traversal"
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        return False, "symbolic link"
    suffix = path.suffix.lower()
    if suffix in BLOCKED_SUFFIXES:
        return False, f"blocked executable type {suffix}"
    if suffix in ARCHIVE_SUFFIXES:
        return False, f"nested archive type {suffix}"
    if info.file_size > MAX_FILE_BYTES:
        return False, "file exceeds size limit"
    return True, ""


def natural_key(value: str) -> list[object]:
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", value)
    ]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def update_project_config(
    project: Path,
    archive_copy: Path,
    index_path: Path,
) -> None:
    config_path = project / "project.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    sources = config.setdefault("sources", {})
    sources["wireframeTool"] = sources.get("wireframeTool") or "Google Stitch"
    sources["wireframeArchive"] = str(archive_copy.relative_to(project))
    sources["wireframeIndex"] = str(index_path.relative_to(project))
    temporary = config_path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(config_path)


def main() -> int:
    args = parse_args()
    archive = Path(args.archive).expanduser().resolve()
    project = Path(args.project_dir).expanduser().resolve()
    if not archive.is_file() or archive.suffix.lower() != ".zip":
        print("ERROR: archive must be an existing .zip file", file=sys.stderr)
        return 2
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        print("ERROR: ZIP archive exceeds 1 GiB", file=sys.stderr)
        return 2
    if not (project / "project.json").is_file():
        print("ERROR: project directory must contain project.json", file=sys.stderr)
        return 2

    digest = file_sha256(archive)
    destination = project / "wireframe-source" / f"{archive.stem}-{digest[:12]}"
    if destination.exists():
        index_path = destination / "wireframe-index.json"
        if index_path.is_file():
            archive_copy = destination / "source.zip"
            if archive_copy.is_file():
                update_project_config(project, archive_copy, index_path)
            print(index_path)
            return 0
        print(f"ERROR: destination already exists: {destination}", file=sys.stderr)
        return 2

    try:
        bundle = zipfile.ZipFile(archive)
    except zipfile.BadZipFile:
        print("ERROR: invalid or corrupted ZIP archive", file=sys.stderr)
        return 2

    with bundle:
        members = [item for item in bundle.infolist() if not item.is_dir()]
        if len(members) > MAX_FILES:
            print(f"ERROR: ZIP contains more than {MAX_FILES} files", file=sys.stderr)
            return 2
        total = sum(item.file_size for item in members)
        if total > MAX_TOTAL_BYTES:
            print("ERROR: ZIP uncompressed size exceeds 2 GiB", file=sys.stderr)
            return 2
        for item in members:
            allowed, reason = safe_member(item)
            if not allowed:
                print(f"ERROR: unsafe ZIP member {item.filename}: {reason}", file=sys.stderr)
                return 2

        destination.mkdir(parents=True)
        extracted: list[Path] = []
        try:
            for item in members:
                relative = PurePosixPath(item.filename)
                target = destination.joinpath(*relative.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(item) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
                extracted.append(target)
        except Exception:
            shutil.rmtree(destination, ignore_errors=True)
            raise

    files = sorted(
        (
            {
                "path": str(path.relative_to(destination)),
                "bytes": path.stat().st_size,
                "kind": (
                    "image"
                    if path.suffix.lower() in IMAGE_SUFFIXES
                    else "text"
                    if path.suffix.lower() in TEXT_SUFFIXES
                    else "asset"
                ),
            }
            for path in extracted
        ),
        key=lambda item: natural_key(item["path"]),
    )
    images = [item["path"] for item in files if item["kind"] == "image"]
    design_docs = [
        item["path"]
        for item in files
        if Path(item["path"]).name.lower() in {"design.md", "readme.md"}
    ]
    index = {
        "schemaVersion": 1,
        "source": {
            "type": "stitch-zip",
            "archiveName": archive.name,
            "sha256": digest,
        },
        "root": str(destination),
        "fileCount": len(files),
        "imageCount": len(images),
        "images": images,
        "designDocuments": design_docs,
        "files": files,
        "agentReadOrder": [
            "Read designDocuments when present",
            "Group images by filename and parent folder",
            "Inspect only the current screen/state family at full resolution",
        ],
        "warnings": (
            []
            if images
            else ["No image was found; ask the PO to re-download all Stitch screens"]
        ),
    }
    index_path = destination / "wireframe-index.json"
    index_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    archive_copy = destination / "source.zip"
    shutil.copy2(archive, archive_copy)
    update_project_config(project, archive_copy, index_path)
    print(index_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
