#!/usr/bin/env python3
"""Store Jupyter or PME credentials through hidden prompts in a mode-0600 file."""

from __future__ import annotations

import argparse
import getpass
import os
import tempfile
from pathlib import Path


DEFAULT_PATH = Path("~/.config/zalopay/jupyterhub.env").expanduser()
ALLOWED_KEYS = ("JUPYTERHUB_TOKEN", "PME_TOKEN", "ZLP_PME_TOKEN")


def parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if key in ALLOWED_KEYS and value:
            values[key] = value
    return values


def prompt_value(label: str) -> str:
    value = getpass.getpass(label).strip()
    if not value:
        raise ValueError("credential cannot be empty")
    if "\n" in value or "\r" in value or "\x00" in value:
        raise ValueError("credential contains an unsupported control character")
    return value


def write_env(path: Path, values: dict[str, str]) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    content = "".join(f"{key}={values[key]}\n" for key in ALLOWED_KEYS if values.get(key))
    handle, temporary = tempfile.mkstemp(prefix=".jupyterhub.", dir=str(path.parent), text=True)
    try:
        os.fchmod(handle, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--jupyter-only", action="store_true")
    mode.add_argument("--pme-only", action="store_true")
    parser.add_argument("--path", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args(argv)

    values = parse_env(args.path.expanduser())
    try:
        if not args.pme_only:
            values["JUPYTERHUB_TOKEN"] = prompt_value("Jupyter token: ")
        if not args.jupyter_only:
            values["PME_TOKEN"] = prompt_value("PME token: ")
            values.pop("ZLP_PME_TOKEN", None)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2

    write_env(args.path.expanduser(), values)
    stored = [key for key in ALLOWED_KEYS if values.get(key)]
    print(
        "Credential categories stored securely: "
        + ", ".join(stored)
        + ". Values were not displayed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
