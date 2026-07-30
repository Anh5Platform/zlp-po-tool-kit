#!/usr/bin/env python3
"""Generate or check the deterministic DataHub catalog index."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from catalog_io import CatalogError, dump_generated_yaml, iter_record_files, load_document


def build_index(root: Path) -> dict:
    datasets: dict[str, str] = {}
    technical_snapshots: dict[str, str] = {}
    domains: dict[str, str] = {}
    aliases: dict[str, str] = {}

    for path in iter_record_files(root):
        record = load_document(path)
        if not isinstance(record, dict):
            raise CatalogError(f"{path}: record must be an object")
        relative = path.relative_to(root).as_posix()
        if record.get("kind") == "Dataset":
            dataset_id = str(record.get("dataset_id", ""))
            if dataset_id in datasets:
                raise CatalogError(
                    f"duplicate dataset_id {dataset_id!r}: {datasets[dataset_id]} and {relative}"
                )
            datasets[dataset_id] = relative
        elif record.get("kind") == "TechnicalMetadataSnapshot":
            snapshot_id = str(record.get("technical_snapshot_id", ""))
            if snapshot_id in technical_snapshots:
                raise CatalogError(
                    f"duplicate technical_snapshot_id {snapshot_id!r}"
                )
            technical_snapshots[snapshot_id] = relative
        elif record.get("kind") == "DomainPack":
            domain_id = str(record.get("domain_id", ""))
            if domain_id in domains:
                raise CatalogError(f"duplicate domain_id {domain_id!r}")
            domains[domain_id] = relative
            for item in record.get("dataset_refs", []):
                dataset_id = str(item.get("dataset_id", ""))
                for alias in item.get("aliases", []):
                    key = f"{domain_id}::{alias}"
                    if key in aliases and aliases[key] != dataset_id:
                        raise CatalogError(f"scoped alias collision: {key}")
                    aliases[key] = dataset_id

    return {
        "catalog_version": 2,
        "generated": True,
        "datasets": dict(sorted(datasets.items())),
        "technical_snapshots": dict(sorted(technical_snapshots.items())),
        "domains": dict(sorted(domains.items())),
        "aliases": dict(sorted(aliases.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog_root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    index_path = root / "catalog-index.yaml"
    try:
        expected = dump_generated_yaml(build_index(root))
    except (CatalogError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.check:
        if not index_path.exists():
            print("ERROR: catalog-index.yaml is missing", file=sys.stderr)
            return 1
        if index_path.read_text(encoding="utf-8") != expected:
            print("ERROR: catalog-index.yaml is stale or hand-edited", file=sys.stderr)
            return 1
        print("Catalog index is deterministic and current.")
        return 0

    index_path.write_text(expected, encoding="utf-8")
    print(f"Generated {index_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
