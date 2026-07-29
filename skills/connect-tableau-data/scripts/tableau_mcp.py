#!/usr/bin/env python3
"""Safely configure and operate a local, single-user Tableau MCP container."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


DEFAULT_CONTAINER = "tableau-mcp"
DEFAULT_PORT = 3927


class ToolError(RuntimeError):
    """A safe, user-facing failure."""


def default_env_file() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "tableau-mcp" / "tableau.env"


def validate_plain_value(name: str, value: str) -> str:
    value = value.strip()
    if not value:
        raise ToolError(f"{name} must not be empty")
    if any(character in value for character in ("\n", "\r", "\0")):
        raise ToolError(f"{name} contains an unsupported control character")
    return value


def validate_server(value: str) -> str:
    value = validate_plain_value("server", value).rstrip("/")
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
        raise ToolError("server must be an HTTPS origin such as https://tableau.example.com")
    if parsed.username or parsed.password:
        raise ToolError("server must not contain credentials")
    return value


def validate_port(value: int) -> int:
    if not 1 <= value <= 65535:
        raise ToolError("port must be between 1 and 65535")
    return value


def read_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise ToolError(f"local configuration not found: {path}")
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key.strip()] = value
    return result


def required_config(path: Path) -> dict[str, str]:
    config = read_env_file(path)
    required = {
        "SERVER",
        "SITE_NAME",
        "PAT_NAME",
        "PAT_VALUE",
        "TRANSPORT",
        "PORT",
        "DANGEROUSLY_DISABLE_OAUTH",
    }
    missing = sorted(key for key in required if not config.get(key))
    if missing:
        raise ToolError("local configuration is missing: " + ", ".join(missing))
    validate_port(int(config["PORT"]))
    return config


def write_config(args: argparse.Namespace) -> None:
    if not args.local_single_user:
        raise ToolError(
            "refusing to disable OAuth without --local-single-user; "
            "shared or remote deployments require approved authentication"
        )
    server = validate_server(args.server)
    site = validate_plain_value("site", args.site)
    pat_name = validate_plain_value("PAT name", args.pat_name)
    port = validate_port(args.port)
    pat_value = validate_plain_value("PAT secret", getpass.getpass("Tableau PAT secret: "))
    path = Path(args.env_file).expanduser().resolve()
    if path.exists() and not args.force:
        raise ToolError(f"configuration already exists: {path}; use --force to replace it")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    content = "\n".join(
        (
            f"SERVER={server}",
            f"SITE_NAME={site}",
            f"PAT_NAME={pat_name}",
            f"PAT_VALUE={pat_value}",
            "TRANSPORT=http",
            f"PORT={port}",
            "DANGEROUSLY_DISABLE_OAUTH=true",
            "",
        )
    )
    descriptor, temporary_name = tempfile.mkstemp(prefix=".tableau.", dir=path.parent)
    try:
        fchmod = getattr(os, "fchmod", None)
        if fchmod is not None:
            fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
        os.replace(temporary_name, path)
        try:
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
    print(f"Wrote protected local configuration: {path}")


def run_command(
    command: list[str], *, capture: bool = False, check: bool = True
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            check=check,
            text=True,
            capture_output=capture,
        )
    except FileNotFoundError as error:
        raise ToolError(f"required command not found: {command[0]}") from error
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or "").strip()
        suffix = f": {detail}" if detail else ""
        raise ToolError(f"command failed: {' '.join(command[:3])}{suffix}") from error


def container_exists(name: str) -> bool:
    result = run_command(
        ["docker", "container", "inspect", name], capture=True, check=False
    )
    return result.returncode == 0


def image_exists(image: str) -> bool:
    result = run_command(["docker", "image", "inspect", image], capture=True, check=False)
    return result.returncode == 0


def load_image(archive: str | None) -> None:
    if not archive:
        return
    path = Path(archive).expanduser().resolve()
    if not path.is_file():
        raise ToolError(f"image archive not found: {path}")
    run_command(["docker", "load", "--input", str(path)])


def preflight(args: argparse.Namespace) -> None:
    failures = 0
    python_version = sys.version_info
    print(
        "[ok] Platform: "
        f"{platform.system()} {platform.release()} ({platform.machine() or 'unknown architecture'})"
    )
    if python_version >= (3, 9):
        print(
            f"[ok] Python {python_version.major}.{python_version.minor} "
            f"via {sys.executable}"
        )
    else:
        print(
            f"[fail] Python 3.9 or newer is required; found "
            f"{python_version.major}.{python_version.minor}"
        )
        failures += 1

    docker_available = shutil.which("docker") is not None
    docker_ready = False
    if not docker_available:
        print("[fail] Docker executable was not found")
        failures += 1
    else:
        docker = run_command(["docker", "version"], capture=True, check=False)
        docker_ready = docker.returncode == 0
        if docker_ready:
            print("[ok] Docker client and daemon are available")
        else:
            print("[fail] Docker is installed but the daemon is unavailable")
            failures += 1

    if args.server:
        server = validate_server(args.server)
        print(f"[ok] Tableau server is a valid HTTPS origin: {server}")

    if args.image_archive:
        archive = Path(args.image_archive).expanduser().resolve()
        if archive.is_file():
            print(f"[ok] Image archive is readable: {archive}")
        else:
            print(f"[fail] Image archive not found: {archive}")
            failures += 1

    if args.image:
        image = validate_plain_value("image", args.image)
        if not docker_ready:
            print(f"[skip] Cannot inspect Docker image until Docker is ready: {image}")
        elif image_exists(image):
            print(f"[ok] Approved Docker image is loaded: {image}")
        elif args.image_archive:
            print(f"[ok] Docker image is not loaded yet; the supplied archive can be loaded")
        else:
            print(f"[fail] Docker image is not loaded and no archive was supplied: {image}")
            failures += 1

    env_file = Path(args.env_file).expanduser().resolve()
    if env_file.exists():
        try:
            required_config(env_file)
            print(f"[ok] Existing local configuration is complete: {env_file}")
            if os.name != "nt" and stat.S_IMODE(env_file.stat().st_mode) & 0o077:
                print("[fail] Existing local configuration permissions are too broad")
                failures += 1
            elif os.name != "nt":
                print("[ok] Existing local configuration permissions are restricted")
        except (ToolError, ValueError) as error:
            print(f"[fail] Existing local configuration is invalid: {error}")
            failures += 1
    else:
        print(f"[info] Local configuration has not been created yet: {env_file}")

    if failures:
        raise ToolError(f"preflight found {failures} failed required check(s)")


def deploy(args: argparse.Namespace) -> None:
    env_file = Path(args.env_file).expanduser().resolve()
    config = required_config(env_file)
    image = validate_plain_value("image", args.image)
    load_image(args.image_archive)
    if not image_exists(image):
        raise ToolError(
            f"Docker image not found: {image}; load the approved compatibility image first"
        )
    if container_exists(args.container):
        raise ToolError(
            f"container already exists: {args.container}; use start or intentionally recreate it"
        )
    port = str(validate_port(int(config["PORT"])))
    run_command(
        [
            "docker",
            "run",
            "--detach",
            "--name",
            args.container,
            "--restart",
            "unless-stopped",
            "--env-file",
            str(env_file),
            "--publish",
            f"127.0.0.1:{port}:{port}",
            image,
        ]
    )


def recreate(args: argparse.Namespace) -> None:
    if container_exists(args.container):
        run_command(["docker", "rm", "--force", args.container])
    deploy(args)


def simple_container_command(action: str, args: argparse.Namespace) -> None:
    if not container_exists(args.container):
        raise ToolError(f"container not found: {args.container}")
    run_command(["docker", action, args.container])


def status(args: argparse.Namespace) -> None:
    run_command(
        [
            "docker",
            "ps",
            "--all",
            "--filter",
            f"name=^{args.container}$",
            "--format",
            "table {{.Names}}\t{{.Status}}\t{{.Ports}}\t{{.Image}}",
        ]
    )


def logs(args: argparse.Namespace) -> None:
    if not container_exists(args.container):
        raise ToolError(f"container not found: {args.container}")
    run_command(["docker", "logs", "--tail", str(args.tail), args.container])


def endpoint_from_config(path: Path) -> str:
    config = required_config(path)
    port = validate_port(int(config["PORT"]))
    return f"http://127.0.0.1:{port}/tableau-mcp"


def client_config(args: argparse.Namespace) -> None:
    endpoint = endpoint_from_config(Path(args.env_file).expanduser().resolve())
    print(
        json.dumps(
            {
                "mcpServers": {
                    "tableau": {
                        "type": "http",
                        "url": endpoint,
                    }
                }
            },
            indent=2,
        )
    )


def doctor(args: argparse.Namespace) -> None:
    failures = 0
    docker = run_command(["docker", "version"], capture=True, check=False)
    if docker.returncode == 0:
        print("[ok] Docker client and daemon are available")
    else:
        print("[fail] Docker is unavailable or the daemon is not running")
        failures += 1

    path = Path(args.env_file).expanduser().resolve()
    try:
        endpoint = endpoint_from_config(path)
        print(f"[ok] Local configuration is complete: {path}")
        if os.name != "nt" and stat.S_IMODE(path.stat().st_mode) & 0o077:
            print("[fail] Local configuration is readable by group or other users")
            failures += 1
        else:
            print("[ok] Local configuration permissions are restricted")
    except (ToolError, ValueError) as error:
        print(f"[fail] {error}")
        endpoint = None
        failures += 1

    if docker.returncode == 0 and container_exists(args.container):
        result = run_command(
            [
                "docker",
                "inspect",
                "--format",
                "{{.State.Status}} {{json .HostConfig.PortBindings}}",
                args.container,
            ],
            capture=True,
            check=False,
        )
        detail = result.stdout.strip()
        if result.returncode == 0 and "127.0.0.1" in detail:
            print(f"[ok] Container exists and publishes on loopback: {detail}")
        else:
            print("[fail] Container is missing a verified loopback-only port binding")
            failures += 1
    else:
        print(f"[fail] Container not found: {args.container}")
        failures += 1

    if endpoint:
        request = urllib.request.Request(endpoint, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=args.timeout) as response:
                print(f"[ok] MCP endpoint is reachable (HTTP {response.status})")
        except urllib.error.HTTPError as error:
            print(f"[ok] MCP endpoint is reachable (HTTP {error.code})")
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            print(f"[fail] MCP endpoint is not reachable: {error}")
            failures += 1

    if failures:
        raise ToolError(f"doctor found {failures} failed required check(s)")


def add_shared_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--env-file", default=str(default_env_file()))
    parser.add_argument("--container", default=DEFAULT_CONTAINER)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Configure and operate a loopback-only Tableau MCP container."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    preflight_parser = subparsers.add_parser("preflight")
    preflight_parser.add_argument("--server")
    preflight_parser.add_argument("--image")
    preflight_parser.add_argument("--image-archive")
    preflight_parser.add_argument("--env-file", default=str(default_env_file()))
    preflight_parser.set_defaults(handler=preflight)

    configure_parser = subparsers.add_parser("configure")
    configure_parser.add_argument("--server", required=True)
    configure_parser.add_argument("--site", required=True)
    configure_parser.add_argument("--pat-name", required=True)
    configure_parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    configure_parser.add_argument("--env-file", default=str(default_env_file()))
    configure_parser.add_argument("--local-single-user", action="store_true")
    configure_parser.add_argument("--force", action="store_true")
    configure_parser.set_defaults(handler=write_config)

    for name, handler in (("deploy", deploy), ("recreate", recreate)):
        action_parser = subparsers.add_parser(name)
        add_shared_options(action_parser)
        action_parser.add_argument("--image", required=True)
        action_parser.add_argument("--image-archive")
        action_parser.set_defaults(handler=handler)

    for name in ("start", "stop", "restart"):
        action_parser = subparsers.add_parser(name)
        add_shared_options(action_parser)
        action_parser.set_defaults(
            handler=lambda args, selected=name: simple_container_command(selected, args)
        )

    status_parser = subparsers.add_parser("status")
    add_shared_options(status_parser)
    status_parser.set_defaults(handler=status)

    logs_parser = subparsers.add_parser("logs")
    add_shared_options(logs_parser)
    logs_parser.add_argument("--tail", type=int, default=100)
    logs_parser.set_defaults(handler=logs)

    config_parser = subparsers.add_parser("client-config")
    config_parser.add_argument("--env-file", default=str(default_env_file()))
    config_parser.set_defaults(handler=client_config)

    doctor_parser = subparsers.add_parser("doctor")
    add_shared_options(doctor_parser)
    doctor_parser.add_argument("--timeout", type=float, default=5.0)
    doctor_parser.set_defaults(handler=doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        if hasattr(args, "tail") and args.tail < 1:
            raise ToolError("tail must be at least 1")
        args.handler(args)
        return 0
    except (ToolError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("error: cancelled", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
