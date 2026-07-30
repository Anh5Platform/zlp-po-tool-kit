#!/usr/bin/env python3
"""Return a small, ranked slice of a ZaloPay PO Kit component catalog."""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path


SECTIONS = (
    "componentSets",
    "components",
    "textStyles",
    "paintStyles",
    "effectStyles",
    "gridStyles",
)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(
        "".join(ch for ch in value if not unicodedata.combining(ch)).split()
    )


def score(name: str, queries: list[str]) -> int:
    candidate = normalize(name)
    best = 0
    for query in queries:
        if candidate == query:
            best = max(best, 100)
        elif candidate.startswith(query):
            best = max(best, 80)
        elif query in candidate:
            best = max(best, 60)
        else:
            words = query.split()
            if words and all(word in candidate for word in words):
                best = max(best, 40)
    return best


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="Catalog JSON downloaded from Bridge")
    parser.add_argument(
        "-s",
        "--search",
        action="append",
        required=True,
        help="Name fragment to find; repeat for several UI nouns",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Maximum results across all sections (default: 30)",
    )
    parser.add_argument(
        "--section",
        action="append",
        choices=SECTIONS,
        help="Restrict sections; repeat as needed",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.limit < 1 or args.limit > 200:
        print("ERROR: --limit must be 1..200", file=sys.stderr)
        return 2
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"ERROR: cannot read catalog: {error}", file=sys.stderr)
        return 2
    if catalog.get("catalogVersion") != 2:
        print("ERROR: expected compact catalogVersion 2; rescan with Bridge 0.4+", file=sys.stderr)
        return 2

    queries = [normalize(value) for value in args.search if normalize(value)]
    if not queries:
        print("ERROR: at least one non-empty search is required", file=sys.stderr)
        return 2
    sections = tuple(args.section or SECTIONS)
    matches: list[tuple[int, str, str, dict]] = []
    for section in sections:
        for raw in catalog.get(section, []):
            item = {"name": raw} if isinstance(raw, str) else raw
            name = item.get("name", "")
            rank = score(name, queries)
            if rank:
                matches.append((rank, name.casefold(), section, item))
    matches.sort(key=lambda value: (-value[0], value[1], value[2]))
    selected = matches[: args.limit]
    results = {section: [] for section in sections}
    for _, _, section, item in selected:
        results[section].append(item)
    results = {section: items for section, items in results.items() if items}

    output = {
        "catalogVersion": catalog["catalogVersion"],
        "kitVersion": catalog.get("kitVersion", "UNSTAMPED"),
        "queries": args.search,
        "matchCount": len(matches),
        "returnedCount": len(selected),
        "results": results,
    }
    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
