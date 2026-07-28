#!/usr/bin/env python3
"""Portable, read-only Jira and Confluence retrieval CLI."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional


SCHEMA_VERSION = "1.0"
DEFAULT_JIRA_FIELDS = (
    "summary,description,issuetype,status,priority,assignee,reporter,labels,"
    "components,fixVersions,parent,created,updated,resolution,comment"
)
SEARCH_JIRA_FIELDS = (
    "summary,issuetype,status,priority,assignee,labels,components,parent,"
    "created,updated,resolution"
)


class ToolError(Exception):
    """A user-safe error with a stable process exit code."""

    def __init__(self, message: str, exit_code: int) -> None:
        super().__init__(message)
        self.exit_code = exit_code


class TextExtractor(HTMLParser):
    """Extract readable text from Confluence storage HTML."""

    BLOCK_TAGS = {
        "address", "article", "aside", "blockquote", "br", "div", "dl", "dt",
        "dd", "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5",
        "h6", "header", "hr", "li", "main", "nav", "ol", "p", "pre", "section",
        "table", "tbody", "td", "tfoot", "th", "thead", "tr", "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, Optional[str]]]
    ) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        value = "".join(self.parts).replace("\xa0", " ")
        value = re.sub(r"[ \t]+", " ", value)
        value = re.sub(r" *\n *", "\n", value)
        return re.sub(r"\n{3,}", "\n\n", value).strip()


def html_to_text(value: str) -> str:
    parser = TextExtractor()
    parser.feed(value or "")
    parser.close()
    return parser.text()


def adf_to_text(value: Any) -> str:
    """Best-effort plain text for Atlassian Document Format or legacy strings."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(filter(None, (adf_to_text(item) for item in value)))
    if not isinstance(value, dict):
        return str(value)

    node_type = value.get("type", "")
    own_text = value.get("text", "") if node_type == "text" else ""
    child_text = "".join(adf_to_text(item) for item in value.get("content", []))
    combined = own_text + child_text
    if node_type in {"paragraph", "heading", "blockquote", "listItem", "codeBlock"}:
        combined += "\n"
    if node_type == "hardBreak":
        combined += "\n"
    return combined


def load_env_file(path_value: Optional[str]) -> None:
    if not path_value:
        return
    path = Path(path_value).expanduser()
    if not path.is_file():
        raise ToolError(f"environment file not found: {path}", 2)
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise ToolError(f"cannot read environment file: {exc}", 2) from exc

    for line_number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            raise ToolError(
                f"invalid environment file entry at line {line_number}", 2
            )
        key, value = line.split("=", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ToolError(
                f"invalid environment variable name at line {line_number}", 2
            )
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key, value)


def resolve_env_file(explicit_path: Optional[str]) -> Optional[str]:
    """Use an explicit file or the current directory's .env, never a parent."""
    if explicit_path:
        return explicit_path
    candidate = Path.cwd() / ".env"
    return str(candidate) if candidate.is_file() else None


def first_env(*names: str) -> str:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def required_env(*names: str) -> str:
    value = first_env(*names)
    if not value:
        raise ToolError(f"missing local configuration: {' or '.join(names)}", 2)
    return value


def authentication(prefix: str) -> str:
    credential = required_env(
        f"{prefix}_API_TOKEN", "ATLASSIAN_API_TOKEN"
    )
    account = first_env(
        f"{prefix}_EMAIL", f"{prefix}_USERNAME", "ATLASSIAN_EMAIL"
    )
    if account:
        encoded = base64.b64encode(
            f"{account}:{credential}".encode("utf-8")
        ).decode("ascii")
        return f"Basic {encoded}"
    return f"Bearer {credential}"


def request_json(url: str, auth: str, timeout: float) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": auth,
            "User-Agent": "zlp-po-tool-kit-fetch-atlassian-data/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code in {401, 403}:
            detail = "authentication or authorisation failed"
        elif exc.code == 429:
            retry_after = exc.headers.get("Retry-After")
            detail = "rate limited"
            if retry_after:
                detail += f"; retry after {retry_after} seconds"
        else:
            body = exc.read(1024).decode("utf-8", errors="replace")
            body = re.sub(r"<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body).strip()[:300]
            detail = body or exc.reason
        raise ToolError(f"HTTP {exc.code}: {detail}", 3) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise ToolError(f"network request failed: {reason}", 3) from exc

    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ToolError("Atlassian returned invalid JSON", 4) from exc


def envelope(
    source: str,
    operation: str,
    request_scope: dict[str, Any],
    data: Any,
    pagination: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source": source,
        "operation": operation,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "request": request_scope,
        "data": data,
        "pagination": pagination or {},
    }


def join_url(base_url: str, path: str, params: dict[str, Any]) -> str:
    base = base_url.rstrip("/")
    query = urllib.parse.urlencode(params, doseq=True)
    return f"{base}{path}?{query}" if query else f"{base}{path}"


def jira_get(args: argparse.Namespace) -> dict[str, Any]:
    base = required_env("JIRA_URL", "ATLASSIAN_URL")
    version = first_env("JIRA_API_VERSION") or "2"
    fields = args.fields or DEFAULT_JIRA_FIELDS
    key = args.issue_key.strip()
    path = f"/rest/api/{urllib.parse.quote(version, safe='')}/issue/{urllib.parse.quote(key, safe='')}"
    payload = request_json(
        join_url(base, path, {"fields": fields}), authentication("JIRA"), args.timeout
    )
    if isinstance(payload, dict):
        fields_payload = payload.get("fields") or {}
        payload["description_text"] = adf_to_text(fields_payload.get("description")).strip()
    return envelope("jira", "get", {"issue_key": key, "fields": fields}, payload)


def jira_search(args: argparse.Namespace) -> dict[str, Any]:
    base = required_env("JIRA_URL", "ATLASSIAN_URL")
    version = first_env("JIRA_API_VERSION") or "2"
    fields = args.fields or SEARCH_JIRA_FIELDS
    params = {
        "jql": args.jql,
        "startAt": args.start_at,
        "maxResults": args.limit,
        "fields": fields,
    }
    payload = request_json(
        join_url(base, f"/rest/api/{urllib.parse.quote(version, safe='')}/search", params),
        authentication("JIRA"),
        args.timeout,
    )
    total = payload.get("total") if isinstance(payload, dict) else None
    issues = payload.get("issues", []) if isinstance(payload, dict) else []
    pagination = {
        "start_at": args.start_at,
        "limit": args.limit,
        "returned": len(issues),
        "total": total,
        "has_more": isinstance(total, int) and args.start_at + len(issues) < total,
    }
    return envelope(
        "jira",
        "search",
        {"jql": args.jql, "fields": fields, "start_at": args.start_at, "limit": args.limit},
        payload,
        pagination,
    )


def escape_cql(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def confluence_search(args: argparse.Namespace) -> dict[str, Any]:
    base = required_env("CONFLUENCE_URL", "ATLASSIAN_URL")
    cql = f'text ~ "{escape_cql(args.query)}" AND type in (page,blogpost)'
    if args.space:
        cql += f' AND space.key = "{escape_cql(args.space)}"'
    params = {
        "cql": cql,
        "start": args.start,
        "limit": args.limit,
        "expand": "space,version",
    }
    payload = request_json(
        join_url(base, "/rest/api/content/search", params),
        authentication("CONFLUENCE"),
        args.timeout,
    )
    results = payload.get("results", []) if isinstance(payload, dict) else []
    total = payload.get("totalSize") if isinstance(payload, dict) else None
    if total is None and isinstance(payload, dict):
        total = payload.get("size")
    pagination = {
        "start": args.start,
        "limit": args.limit,
        "returned": len(results),
        "total": total,
        "has_more": isinstance(total, int) and args.start + len(results) < total,
    }
    scope = {"query": args.query, "space": args.space, "start": args.start, "limit": args.limit}
    return envelope("confluence", "search", scope, payload, pagination)


def confluence_fetch(args: argparse.Namespace) -> dict[str, Any]:
    base = required_env("CONFLUENCE_URL", "ATLASSIAN_URL")
    page_id = args.page_id.strip()
    path = f"/rest/api/content/{urllib.parse.quote(page_id, safe='')}"
    payload = request_json(
        join_url(base, path, {"expand": "body.storage,space,version,history"}),
        authentication("CONFLUENCE"),
        args.timeout,
    )
    if isinstance(payload, dict):
        storage = (
            ((payload.get("body") or {}).get("storage") or {}).get("value") or ""
        )
        payload["content_text"] = html_to_text(storage)
        links = payload.get("_links") or {}
        if links.get("webui"):
            payload["web_url"] = base.rstrip("/") + links["webui"]
    return envelope("confluence", "fetch", {"page_id": page_id}, payload)


def field_name(value: Any) -> str:
    return value.get("name", "") if isinstance(value, dict) else str(value or "")


def markdown(result: dict[str, Any]) -> str:
    source = result["source"]
    operation = result["operation"]
    data = result["data"] if isinstance(result["data"], dict) else {}
    lines = [f"Retrieved: {result['retrieved_at']}"]

    if source == "jira" and operation == "get":
        fields = data.get("fields") or {}
        lines.insert(0, f"# {data.get('key', '')} — {fields.get('summary', '')}")
        lines.extend(
            [
                f"Status: {field_name(fields.get('status'))}",
                f"Type: {field_name(fields.get('issuetype'))}",
                f"Priority: {field_name(fields.get('priority'))}",
                "",
                "## Description",
                data.get("description_text") or "(empty)",
            ]
        )
    elif source == "jira" and operation == "search":
        lines.insert(0, f"# Jira search ({len(data.get('issues', []))} returned)")
        lines.extend(["", "| Key | Status | Assignee | Updated | Summary |", "| --- | --- | --- | --- | --- |"])
        for issue in data.get("issues", []):
            fields = issue.get("fields") or {}
            assignee = fields.get("assignee") or {}
            summary = str(fields.get("summary") or "").replace("|", "\\|")
            lines.append(
                f"| {issue.get('key', '')} | {field_name(fields.get('status'))} | "
                f"{assignee.get('displayName', '')} | {fields.get('updated', '')} | {summary} |"
            )
    elif source == "confluence" and operation == "search":
        results = data.get("results", [])
        lines.insert(0, f"# Confluence search ({len(results)} returned)")
        for item in results:
            space = item.get("space") or {}
            lines.append(
                f"- {item.get('title', '')} (ID: {item.get('id', '')}, "
                f"space: {space.get('key', '')})"
            )
    elif source == "confluence" and operation == "fetch":
        lines.insert(0, f"# {data.get('title', '')}")
        lines.extend(
            [
                f"Page ID: {data.get('id', '')}",
                f"URL: {data.get('web_url', '')}",
                "",
                data.get("content_text") or "(empty)",
            ]
        )
    else:
        lines.append(json.dumps(data, ensure_ascii=False, indent=2))
    return "\n".join(lines).rstrip() + "\n"


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", choices=("json", "markdown"), default="json")
    parser.add_argument("--env-file", help="explicit local environment file")
    parser.add_argument("--timeout", type=float, default=30.0)


def bounded_int(minimum: int, maximum: int):
    def parse(value: str) -> int:
        number = int(value)
        if number < minimum or number > maximum:
            raise argparse.ArgumentTypeError(
                f"must be between {minimum} and {maximum}"
            )
        return number
    return parse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    services = parser.add_subparsers(dest="service", required=True)

    jira = services.add_parser("jira")
    jira_commands = jira.add_subparsers(dest="operation", required=True)
    jira_get_parser = jira_commands.add_parser("get")
    jira_get_parser.add_argument("issue_key")
    jira_get_parser.add_argument("--fields")
    add_common(jira_get_parser)
    jira_get_parser.set_defaults(handler=jira_get)

    jira_search_parser = jira_commands.add_parser("search")
    jira_search_parser.add_argument("jql")
    jira_search_parser.add_argument("--fields")
    jira_search_parser.add_argument("--limit", type=bounded_int(1, 100), default=25)
    jira_search_parser.add_argument("--start-at", type=bounded_int(0, 1_000_000), default=0)
    add_common(jira_search_parser)
    jira_search_parser.set_defaults(handler=jira_search)

    confluence = services.add_parser("confluence")
    confluence_commands = confluence.add_subparsers(dest="operation", required=True)
    confluence_search_parser = confluence_commands.add_parser("search")
    confluence_search_parser.add_argument("query")
    confluence_search_parser.add_argument("--space")
    confluence_search_parser.add_argument("--limit", type=bounded_int(1, 100), default=10)
    confluence_search_parser.add_argument("--start", type=bounded_int(0, 1_000_000), default=0)
    add_common(confluence_search_parser)
    confluence_search_parser.set_defaults(handler=confluence_search)

    confluence_fetch_parser = confluence_commands.add_parser("fetch")
    confluence_fetch_parser.add_argument("page_id")
    add_common(confluence_fetch_parser)
    confluence_fetch_parser.set_defaults(handler=confluence_fetch)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        load_env_file(resolve_env_file(args.env_file))
        result = args.handler(args)
        if args.output == "json":
            json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(markdown(result))
        return 0
    except ToolError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
