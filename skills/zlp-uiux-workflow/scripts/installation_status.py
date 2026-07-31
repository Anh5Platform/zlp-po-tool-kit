#!/usr/bin/env python3
"""Read the Fast Mode installation status from the local relay."""

from __future__ import annotations

import json
import urllib.error
import urllib.request


def main() -> int:
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:3847/status", timeout=3
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        print(
            json.dumps(
                {
                    "status": "RELAY_NOT_READY",
                    "next": "Chạy lại portable bootstrap --apply.",
                    "error": str(error),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    print(
        json.dumps(
            result.get("installation", result),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
