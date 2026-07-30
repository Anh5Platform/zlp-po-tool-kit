#!/usr/bin/env python3
"""Classify the change between two immutable SchemaSnapshot records."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from catalog_io import load_document


def classify(old: dict, new: dict) -> dict:
    old_fields = {field["name"]: field for field in old.get("fields", [])}
    new_fields = {field["name"]: field for field in new.get("fields", [])}
    added = sorted(new_fields.keys() - old_fields.keys())
    removed = sorted(old_fields.keys() - new_fields.keys())
    changed = []
    for name in sorted(old_fields.keys() & new_fields.keys()):
        before = old_fields[name]
        after = new_fields[name]
        if (
            before.get("native_type") != after.get("native_type")
            or before.get("nullable") != after.get("nullable")
        ):
            changed.append(name)

    if removed and added:
        category = "unknown"
    elif removed or changed:
        category = "breaking"
    else:
        category = "additive"
    return {
        "classification": category,
        "added_fields": added,
        "removed_fields": removed,
        "changed_type_or_nullability": changed,
        "rename_inference": "not_performed",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old_snapshot", type=Path)
    parser.add_argument("new_snapshot", type=Path)
    args = parser.parse_args()
    old = load_document(args.old_snapshot)
    new = load_document(args.new_snapshot)
    if old.get("kind") != "SchemaSnapshot" or new.get("kind") != "SchemaSnapshot":
        print("ERROR: both inputs must be SchemaSnapshot records", file=sys.stderr)
        return 2
    if old.get("dataset_id") != new.get("dataset_id"):
        print("ERROR: snapshots belong to different datasets", file=sys.stderr)
        return 2
    print(json.dumps(classify(old, new), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
