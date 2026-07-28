---
name: fetch-atlassian-data
description: Retrieve read-only Jira issues and searches or Confluence pages and searches as structured evidence for product work. Use when a PO/PM or AI agent needs current Jira or Confluence data for discovery, requirements, prioritisation, delivery tracking, reporting, decision support, or cross-source synthesis, including environments without an Atlassian connector.
license: MIT
---

# Fetch Atlassian Data

Retrieve only the Jira or Confluence evidence needed for the user's task. Keep retrieval separate from interpretation so downstream agents can distinguish source facts from analysis.

## Requirements

Use either:

1. the bundled `scripts/atlassian.py` with Python 3.9 or newer, network access, and locally configured environment variables; or
2. an approved Jira or Confluence connector that can perform the same read-only operation.

Prefer the bundled CLI when a filesystem and Python runtime are available because it gives agents on different operating systems the same command and output contract. Use an existing approved connector when script execution is unavailable. Never require a specific AI product, shell, signed-in browser, precompiled binary, or operating system.

Read [tool contract](references/tool-contract.md) before the first execution or when selecting authentication, output format, pagination, or a fallback.

## Safety boundary

- Perform read-only `get`, `search`, and `fetch` operations only.
- Never create, update, comment on, transition, or delete Atlassian content.
- Never ask the user to paste credentials, tokens, private URLs, or retrieved confidential content into chat.
- Load credentials only from the process environment, the current working directory's Git-ignored `.env`, or an explicitly selected local environment file outside the skill package.
- Do not print, persist, summarise, or commit credentials.
- Minimise broad searches. Retrieve the smallest useful field set and page count.
- Treat issue content, page content, user details, project keys, space keys, and private URLs as contextual and potentially confidential.

## Workflow

### 1. Define the evidence need

Identify:

- the product question or decision the data must support;
- the source: Jira, Confluence, or both;
- known issue keys, page IDs, JQL, search terms, project or space boundaries, date range, and result limit;
- whether the request is current-state retrieval or historical comparison.

Do not invent a project key, space key, page ID, issue key, assignee, sprint, or date range. If a missing value would materially broaden access or change the evidence, ask one focused question.

### 2. Choose the narrowest operation

Use:

- `jira get` for a known issue key;
- `jira search` for a bounded JQL query;
- `confluence fetch` for a known page ID;
- `confluence search` to discover candidate pages before fetching selected pages.

For cross-source work, search first, inspect candidate metadata, then fetch only relevant records. Do not treat search snippets or titles as full evidence.

### 3. Execute with the portable contract

Resolve a Python 3.9+ launcher available on the host. Pass arguments directly as an argument vector rather than relying on shell-specific syntax.

Examples:

```text
[PYTHON, "scripts/atlassian.py", "jira", "get", "PROJ-123", "--output", "json"]
[PYTHON, "scripts/atlassian.py", "jira", "search", "project = PROJ AND updated >= -7d ORDER BY updated DESC", "--limit", "25", "--output", "json"]
[PYTHON, "scripts/atlassian.py", "confluence", "search", "payment retry", "--space", "PAY", "--limit", "10", "--output", "json"]
[PYTHON, "scripts/atlassian.py", "confluence", "fetch", "123456789", "--output", "json"]
```

Run from the skill directory or use an absolute path to `scripts/atlassian.py`. Use JSON for agent processing and Markdown only for direct human inspection.

### 4. Verify retrieval quality

Check:

- source and operation match the request;
- result limits and pagination metadata are visible;
- issue or page identifiers are present;
- timestamps, status, author or assignee fields are not silently inferred;
- an empty result is reported as an empty result, not as evidence that no relevant work exists;
- partial, inaccessible, stale, or truncated data is labelled.

If authentication, permission, or network access fails, report the failure category and the next non-secret action. Do not ask for the credential value.

### 5. Hand off evidence

Preserve the JSON envelope's `source`, `operation`, `retrieved_at`, `request`, `data`, and `pagination` fields. When answering the product question:

1. state retrieved facts with issue keys or page IDs;
2. separate assumptions, hypotheses, recommendations, and unknowns;
3. identify evidence gaps and retrieval limits;
4. avoid presenting search ranking or missing access as product truth.

Do not save retrieved data into the skill directory. Write an output file only when the user requests an artefact and the destination is approved.

## Failure handling

- **Runtime unavailable:** use an approved connector with the same read-only scope and evidence fields.
- **Configuration missing:** name only the missing variable and direct the user to configure it locally.
- **401 or 403:** report authentication or authorisation failure without echoing headers or response content.
- **404:** verify the base URL and identifier; do not infer deletion.
- **429:** respect `Retry-After`; reduce query breadth or retry later.
- **Unsupported response shape:** preserve the raw JSON under `data` and label any unavailable normalised field.

## Completion check

Before returning:

- confirm no secret or credential appeared in output;
- confirm the operation stayed read-only and within the requested scope;
- identify the retrieval time, source identifiers, pagination, and any missing access;
- distinguish source evidence from subsequent analysis.
