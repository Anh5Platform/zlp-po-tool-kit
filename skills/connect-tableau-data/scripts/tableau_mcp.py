#!/usr/bin/env python3
"""Safely configure and operate a local, single-user Tableau MCP container."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlparse


DEFAULT_CONTAINER = "tableau-mcp"
DEFAULT_PORT = 3927
DEFAULT_PROFILE = "default"
DEFAULT_API_VERSION = "3.19"
DEFAULT_MAX_RESULT_LIMIT = 1000
DEFAULT_EXPORT_MAX_BYTES = 10 * 1024 * 1024
ATLAS_SERVER = "https://atlas.vng.com.vn"
ATLAS_SITE = "ZLPDataServices"
PROFILE_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


class ToolError(RuntimeError):
    """A safe, user-facing failure."""


def config_base_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "tableau-mcp"


def validate_profile(value: str) -> str:
    value = value.strip().lower()
    if not PROFILE_PATTERN.fullmatch(value):
        raise ToolError(
            "profile must use 1-32 lowercase letters, numbers, hyphens, or underscores"
        )
    return value


def default_env_file(profile: str = DEFAULT_PROFILE) -> Path:
    profile = validate_profile(profile)
    if profile == DEFAULT_PROFILE:
        return config_base_dir() / "tableau.env"
    return config_base_dir() / "profiles" / profile / "tableau.env"


def env_file_from_args(args: argparse.Namespace) -> Path:
    profile = validate_profile(getattr(args, "profile", DEFAULT_PROFILE))
    supplied = getattr(args, "env_file", None)
    if supplied:
        return Path(supplied).expanduser().resolve()
    return default_env_file(profile).resolve()


def container_from_args(args: argparse.Namespace) -> str:
    supplied = getattr(args, "container", None)
    if supplied:
        return validate_plain_value("container", supplied)
    profile = validate_profile(getattr(args, "profile", DEFAULT_PROFILE))
    return DEFAULT_CONTAINER if profile == DEFAULT_PROFILE else f"{DEFAULT_CONTAINER}-{profile}"


def default_port_for_profile(profile: str) -> int:
    profile = validate_profile(profile)
    if profile == DEFAULT_PROFILE:
        return DEFAULT_PORT
    digest = hashlib.sha256(profile.encode("utf-8")).digest()
    return 40000 + int.from_bytes(digest[:2], "big") % 10000


def client_name_for_profile(profile: str) -> str:
    profile = validate_profile(profile)
    return "tableau" if profile == DEFAULT_PROFILE else f"tableau-{profile}"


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


def validate_api_version(value: str) -> str:
    value = validate_plain_value("API version", value)
    if not re.fullmatch(r"\d+\.\d+", value):
        raise ToolError("API version must look like 3.19")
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


def prompt_value(label: str, current: str | None) -> str:
    if current:
        return current
    if not sys.stdin.isatty():
        raise ToolError(f"{label} is required in non-interactive mode")
    return input(f"{label}: ")


def write_config(args: argparse.Namespace) -> None:
    if not args.local_single_user:
        raise ToolError(
            "refusing to disable OAuth without --local-single-user; "
            "shared or remote deployments require approved authentication"
        )
    profile = validate_profile(args.profile)
    if args.max_result_limit < 1:
        raise ToolError("max result limit must be at least 1")
    api_version = validate_api_version(args.api_version)
    atlas_server = ATLAS_SERVER if args.atlas else None
    atlas_site = ATLAS_SITE if args.atlas else None
    server = validate_server(prompt_value("Tableau server", args.server or atlas_server))
    site = validate_plain_value(
        "site", prompt_value("Tableau site", args.site or atlas_site)
    )
    pat_name = validate_plain_value(
        "PAT name", prompt_value("Tableau PAT name", args.pat_name)
    )
    port = validate_port(args.port or default_port_for_profile(profile))
    pat_value = validate_plain_value("PAT secret", getpass.getpass("Tableau PAT secret: "))
    path = env_file_from_args(args)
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
            f"MAX_RESULT_LIMIT={args.max_result_limit}",
            f"API_VERSION={api_version}",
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

    env_file = env_file_from_args(args)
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
    env_file = env_file_from_args(args)
    config = required_config(env_file)
    image = validate_plain_value("image", args.image)
    container = container_from_args(args)
    load_image(args.image_archive)
    if not image_exists(image):
        raise ToolError(
            f"Docker image not found: {image}; load the approved compatibility image first"
        )
    if container_exists(container):
        raise ToolError(
            f"container already exists: {container}; use start or intentionally recreate it"
        )
    port = str(validate_port(int(config["PORT"])))
    run_command(
        [
            "docker",
            "run",
            "--detach",
            "--name",
            container,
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
    container = container_from_args(args)
    if container_exists(container):
        run_command(["docker", "rm", "--force", container])
    deploy(args)


def simple_container_command(action: str, args: argparse.Namespace) -> None:
    container = container_from_args(args)
    if not container_exists(container):
        raise ToolError(f"container not found: {container}")
    run_command(["docker", action, container])


def status(args: argparse.Namespace) -> None:
    container = container_from_args(args)
    run_command(
        [
            "docker",
            "ps",
            "--all",
            "--filter",
            f"name=^{container}$",
            "--format",
            "table {{.Names}}\t{{.Status}}\t{{.Ports}}\t{{.Image}}",
        ]
    )


def logs(args: argparse.Namespace) -> None:
    container = container_from_args(args)
    if not container_exists(container):
        raise ToolError(f"container not found: {container}")
    run_command(["docker", "logs", "--tail", str(args.tail), container])


def endpoint_from_config(path: Path) -> str:
    config = required_config(path)
    port = validate_port(int(config["PORT"]))
    return f"http://127.0.0.1:{port}/tableau-mcp"


def client_config(args: argparse.Namespace) -> None:
    profile = validate_profile(args.profile)
    endpoint = endpoint_from_config(env_file_from_args(args))
    print(
        json.dumps(
            {
                "mcpServers": {
                    client_name_for_profile(profile): {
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

    path = env_file_from_args(args)
    container = container_from_args(args)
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

    if docker.returncode == 0 and container_exists(container):
        result = run_command(
            [
                "docker",
                "inspect",
                "--format",
                "{{.State.Status}} {{json .HostConfig.PortBindings}}",
                container,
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
        print(f"[fail] Container not found: {container}")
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


def git_roots_for_current_run() -> list[Path]:
    roots: list[Path] = []
    for starting_path in (Path.cwd().resolve(), Path(__file__).resolve()):
        for candidate in (starting_path, *starting_path.parents):
            if (candidate / ".git").exists():
                if candidate not in roots:
                    roots.append(candidate)
                break
    return roots


def ensure_export_destination(path_value: str, *, force: bool) -> Path:
    path = Path(path_value).expanduser().resolve()
    if path.suffix.lower() != ".csv":
        raise ToolError("export output must use a .csv extension")
    for root in git_roots_for_current_run():
        try:
            path.relative_to(root)
        except ValueError:
            continue
        raise ToolError(
            f"refusing to write retrieved Tableau data inside a Git repository: {root}"
        )
    if path.exists() and not force:
        raise ToolError(f"export output already exists: {path}; use --force to replace it")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def open_tableau_request(
    request: urllib.request.Request, *, timeout: float
):
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        raise ToolError(f"Tableau request failed (HTTP {error.code})") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ToolError(f"Tableau request failed: {error}") from error


def export_view_data(args: argparse.Namespace) -> None:
    if args.max_bytes < 1:
        raise ToolError("max bytes must be at least 1")
    if args.timeout <= 0:
        raise ToolError("timeout must be greater than 0")

    path = env_file_from_args(args)
    config = required_config(path)
    server = validate_server(config["SERVER"])
    site = validate_plain_value("site", config["SITE_NAME"])
    view_id = validate_plain_value("view ID", args.view_id)
    api_version = validate_api_version(
        args.api_version or config.get("API_VERSION", DEFAULT_API_VERSION)
    )
    destination = ensure_export_destination(args.output, force=args.force)
    api_base = f"{server}/api/{api_version}"

    sign_in_payload = json.dumps(
        {
            "credentials": {
                "personalAccessTokenName": config["PAT_NAME"],
                "personalAccessTokenSecret": config["PAT_VALUE"],
                "site": {"contentUrl": site},
            }
        }
    ).encode("utf-8")
    sign_in_request = urllib.request.Request(
        f"{api_base}/auth/signin",
        data=sign_in_payload,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method="POST",
    )

    auth_header_value: str | None = None
    site_id: str | None = None
    temporary_name: str | None = None
    try:
        with open_tableau_request(sign_in_request, timeout=args.timeout) as response:
            try:
                credentials = json.loads(response.read().decode("utf-8"))["credentials"]
                auth_header_value = validate_plain_value(
                    "Tableau auth token", credentials["token"]
                )
                site_id = validate_plain_value(
                    "Tableau site ID", credentials["site"]["id"]
                )
            except (KeyError, TypeError, json.JSONDecodeError, UnicodeDecodeError) as error:
                raise ToolError("Tableau sign-in returned an unexpected response") from error

        data_request = urllib.request.Request(
            f"{api_base}/sites/{quote(site_id, safe='')}/views/"
            f"{quote(view_id, safe='')}/data",
            headers={"Accept": "text/csv", "X-Tableau-Auth": auth_header_value},
            method="GET",
        )
        with open_tableau_request(data_request, timeout=args.timeout) as response:
            content_length = response.headers.get("Content-Length")
            if content_length:
                try:
                    declared_length = int(content_length)
                except ValueError:
                    declared_length = 0
                if declared_length > args.max_bytes:
                    raise ToolError(
                        f"Tableau CSV exceeds the {args.max_bytes}-byte export limit"
                    )
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=".tableau-export.", dir=destination.parent
            )
            bytes_written = 0
            try:
                fchmod = getattr(os, "fchmod", None)
                if fchmod is not None:
                    fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
                with os.fdopen(descriptor, "wb") as stream:
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        bytes_written += len(chunk)
                        if bytes_written > args.max_bytes:
                            raise ToolError(
                                f"Tableau CSV exceeds the {args.max_bytes}-byte export limit"
                            )
                        stream.write(chunk)
                os.replace(temporary_name, destination)
                temporary_name = None
                try:
                    destination.chmod(stat.S_IRUSR | stat.S_IWUSR)
                except OSError:
                    pass
            finally:
                if temporary_name and os.path.exists(temporary_name):
                    os.unlink(temporary_name)

        print(
            f"Exported {bytes_written} bytes of permitted view CSV to: {destination}"
        )
    finally:
        if auth_header_value:
            sign_out_request = urllib.request.Request(
                f"{api_base}/auth/signout",
                headers={"X-Tableau-Auth": auth_header_value},
                method="POST",
            )
            try:
                with urllib.request.urlopen(sign_out_request, timeout=args.timeout):
                    pass
            except (
                urllib.error.HTTPError,
                urllib.error.URLError,
                TimeoutError,
                OSError,
            ):
                pass


def add_shared_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--profile", default=DEFAULT_PROFILE)
    parser.add_argument("--env-file")
    parser.add_argument("--container")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Configure and operate a loopback-only Tableau MCP container."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    preflight_parser = subparsers.add_parser("preflight")
    preflight_parser.add_argument("--server")
    preflight_parser.add_argument("--image")
    preflight_parser.add_argument("--image-archive")
    preflight_parser.add_argument("--profile", default=DEFAULT_PROFILE)
    preflight_parser.add_argument("--env-file")
    preflight_parser.set_defaults(handler=preflight)

    configure_parser = subparsers.add_parser("configure")
    configure_parser.add_argument("--profile", default=DEFAULT_PROFILE)
    configure_parser.add_argument("--server")
    configure_parser.add_argument("--site")
    configure_parser.add_argument("--pat-name")
    configure_parser.add_argument("--atlas", action="store_true")
    configure_parser.add_argument("--port", type=int)
    configure_parser.add_argument("--env-file")
    configure_parser.add_argument("--api-version", default=DEFAULT_API_VERSION)
    configure_parser.add_argument(
        "--max-result-limit", type=int, default=DEFAULT_MAX_RESULT_LIMIT
    )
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
    config_parser.add_argument("--profile", default=DEFAULT_PROFILE)
    config_parser.add_argument("--env-file")
    config_parser.set_defaults(handler=client_config)

    export_parser = subparsers.add_parser("export-view-data")
    export_parser.add_argument("--profile", default=DEFAULT_PROFILE)
    export_parser.add_argument("--env-file")
    export_parser.add_argument("--view-id", required=True)
    export_parser.add_argument("--output", required=True)
    export_parser.add_argument("--api-version")
    export_parser.add_argument(
        "--max-bytes", type=int, default=DEFAULT_EXPORT_MAX_BYTES
    )
    export_parser.add_argument("--timeout", type=float, default=30.0)
    export_parser.add_argument("--force", action="store_true")
    export_parser.set_defaults(handler=export_view_data)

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
