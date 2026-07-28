# Portable Atlassian Tool Contract

Use this reference to configure or execute `scripts/atlassian.py`, or to reproduce its contract with an approved connector.

## Contents

- Runtime and invocation
- Configuration
- Commands
- Output contract
- Authentication
- Errors and fallbacks

## Runtime and invocation

Require Python 3.9 or newer. The script uses only the Python standard library and runs on Windows, macOS, and Linux.

Resolve the host's Python launcher rather than assuming one command name. Common launchers include `python3`, `python`, and `py -3`. Invoke the script with an argument vector so quoting rules do not depend on a shell.

When invoked from the repository root, the CLI automatically loads only `./.env` from that directory. It never searches parent directories. Process environment values take precedence.

All commands accept:

- `--output json|markdown` (default: `json`)
- `--env-file PATH` to load a different local environment file without overriding variables already present in the process
- `--timeout SECONDS` (default: `30`)

Place common options after the leaf operation, as shown in the command examples.

## Configuration

Configure values locally. Never put values in the skill, a prompt, command arguments, logs, examples, or source control.

| Purpose | Variable | Default |
| --- | --- | --- |
| Jira base URL | `JIRA_URL` | Required |
| Jira account name | `JIRA_EMAIL` or `JIRA_USERNAME` | Empty for Bearer authentication |
| Jira token | `JIRA_API_TOKEN` | Required |
| Jira REST version | `JIRA_API_VERSION` | `2` |
| Confluence base URL | `CONFLUENCE_URL` | Required |
| Confluence account name | `CONFLUENCE_EMAIL` or `CONFLUENCE_USERNAME` | Empty for Bearer authentication |
| Confluence token | `CONFLUENCE_API_TOKEN` | Required |

Always configure Jira and Confluence credentials separately. Do not reuse one service's token as an implicit fallback for the other service. Set the URLs independently because their REST roots may differ. For Atlassian Cloud, a Confluence URL commonly includes its `/wiki` context path; verify the organisation's actual URL instead of constructing one.

An environment file may contain blank lines, comments, and simple `NAME=value` entries. The script does not expand variables or execute file contents. Process environment values take precedence. Ensure the file is excluded from source control.

## Commands

### Jira issue

```text
[PYTHON, SCRIPT, "jira", "get", ISSUE_KEY, "--output", "json"]
```

Optional:

- `--fields` with a comma-separated Jira field list

The default fields cover summary, description, type, status, priority, assignee, reporter, labels, components, fix versions, parent, created, updated, resolution, and comments. Add the deployment's sprint field explicitly when needed because its field identifier is not consistent across Jira installations.

### Jira search

```text
[PYTHON, SCRIPT, "jira", "search", JQL, "--limit", "25", "--start-at", "0", "--output", "json"]
```

Optional:

- `--fields` with a comma-separated field list
- `--limit` from 1 to 100
- `--start-at` for pagination

Use bounded JQL. Include a project, date range, sprint, issue key set, or another relevant scope whenever possible.

### Confluence page search

```text
[PYTHON, SCRIPT, "confluence", "search", QUERY, "--space", SPACE_KEY, "--limit", "10", "--start", "0", "--output", "json"]
```

`--space` is optional but preferred when known. The tool safely escapes the query and space key before constructing CQL.

### Confluence page fetch

```text
[PYTHON, SCRIPT, "confluence", "fetch", PAGE_ID, "--output", "json"]
```

The result includes page metadata, storage-format HTML, and extracted plain text. Use the plain text for analysis and retain the storage body only when structure or formatting matters.

## Output contract

JSON output uses this stable envelope:

```json
{
  "schema_version": "1.0",
  "source": "jira",
  "operation": "search",
  "retrieved_at": "ISO-8601 UTC timestamp",
  "request": {},
  "data": {},
  "pagination": {}
}
```

- `request` contains non-secret scope such as issue key, page ID, JQL, query, fields, and limits.
- `data` contains the API response plus useful normalised text fields.
- `pagination` contains available totals, offsets, limits, and continuation indicators. An empty object means the operation is not paginated.
- `retrieved_at` records retrieval time, not the source record's update time.

Markdown output is a compact inspection view and is not a stable machine schema.

When replacing the CLI with a connector, retain equivalent source identifiers, update timestamps, request scope, pagination, and retrieval time in the handoff.

## Authentication

If an account name and token are available, use HTTP Basic authentication, which supports common Atlassian Cloud API-token setups. If only a token is available, use Bearer authentication, which supports common Jira or Confluence Data Center personal-access-token setups.

Authentication support does not prove that a deployment permits the method. Verify the organisation's approved method and read-only permissions. Do not downgrade TLS validation.

## Errors and fallbacks

The CLI writes failures to standard error and returns a non-zero exit code:

- `2`: invalid arguments, missing configuration, or invalid local environment file
- `3`: network or HTTP failure
- `4`: invalid or unsupported response data

The CLI suppresses response bodies for authentication and authorisation failures. For other HTTP errors it includes only a short sanitised message.

If the API shape differs:

1. keep the raw JSON response;
2. label missing normalised fields;
3. inspect the configured Jira API version or Confluence deployment;
4. update the tool only when the change remains backwards-compatible or is explicitly versioned.
