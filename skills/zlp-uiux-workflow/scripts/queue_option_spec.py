#!/usr/bin/env python3
"""Queue one option-spec v2 for the local Figma Bridge."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, help="Path to option-spec JSON.")
    parser.add_argument(
        "--endpoint",
        default="http://127.0.0.1:3847/option-spec",
        help="Local Bridge queue endpoint.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = Path(args.spec).expanduser().resolve()
    value = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(value, dict)
        or value.get("version") != 2
        or not isinstance(value.get("project"), str)
        or not isinstance(value.get("screenGroups"), list)
        or not value["screenGroups"]
    ):
        raise SystemExit("ERROR: option spec v2 không hợp lệ")
    request = urllib.request.Request(
        args.endpoint,
        data=json.dumps(value, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        raise SystemExit(
            "ERROR: Local Bridge queue chưa chạy. Mở lại Codex/Claude sau "
            f"setup hoặc kiểm tra localhost:3847. ({error})"
        ) from error
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
