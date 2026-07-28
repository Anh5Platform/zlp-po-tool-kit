# Local Jira and Confluence Setup

Configure one local `.env` file at the repository root for every skill and script in this folder. Keep this file on the local machine only.

## What this setup enables

The `fetch-atlassian-data` skill can read:

- a Jira issue by key;
- Jira issues through bounded JQL;
- Confluence search results;
- a Confluence page by ID.

The integration is read-only. It does not create, edit, comment on, transition, or delete Atlassian content.

## 1. Check the runtime

Install Python 3.9 or newer and confirm that one of these commands works:

### macOS or Linux

```bash
python3 --version
```

### Windows PowerShell

```powershell
py -3 --version
```

The bundled CLI uses only the Python standard library. No package installation is required.

## 2. Create the local environment file

Run this from the repository root.

### macOS or Linux

```bash
cp .env.example .env
chmod 600 .env
```

### Windows PowerShell

```powershell
Copy-Item .env.example .env
```

Restrict `.env` to the current Windows user if the machine or folder is shared.

The repository's `.gitignore` excludes `.env` and other local environment variants. Confirm before adding files to Git:

```text
git status --short
```

`.env` must not appear in the result.

## 3. Configure authentication locally

Open `.env` in a local text editor. Do not paste its contents into an AI chat, ticket, document, commit, or terminal command.

### Atlassian Cloud

Set:

```text
ATLASSIAN_EMAIL
ATLASSIAN_API_TOKEN
JIRA_URL
CONFLUENCE_URL
```

Use the Jira site root for `JIRA_URL`. A Confluence Cloud root commonly includes `/wiki`; verify the actual site URL instead of assuming it.

The tool uses HTTP Basic authentication when both the account email and token are configured.

### Jira or Confluence Data Center

Set:

```text
ATLASSIAN_API_TOKEN
JIRA_URL
CONFLUENCE_URL
```

Leave `ATLASSIAN_EMAIL` blank when the deployment uses a personal access token with Bearer authentication.

If Jira and Confluence require different accounts or tokens, use service-specific variables:

```text
JIRA_EMAIL
JIRA_USERNAME
JIRA_API_TOKEN
CONFLUENCE_EMAIL
CONFLUENCE_USERNAME
CONFLUENCE_API_TOKEN
```

Service-specific values take precedence over the shared `ATLASSIAN_*` values.

Use the minimum read-only permissions required by the organisation. Credential creation, scope and expiry policies vary by Atlassian deployment; follow the organisation's approved process.

## 4. Test the configuration

Run commands from the repository root. The CLI automatically loads only `./.env` from the current working directory. Process environment variables take precedence.

Replace the example issue key, JQL, search term and page ID with small, non-sensitive test targets that the account may access.

### macOS or Linux

```bash
python3 skills/fetch-atlassian-data/scripts/atlassian.py jira get PROJ-123 --output markdown
python3 skills/fetch-atlassian-data/scripts/atlassian.py jira search "project = PROJ ORDER BY updated DESC" --limit 3 --output markdown
python3 skills/fetch-atlassian-data/scripts/atlassian.py confluence search "test page" --limit 3 --output markdown
python3 skills/fetch-atlassian-data/scripts/atlassian.py confluence fetch 123456789 --output markdown
```

### Windows PowerShell

```powershell
py -3 skills/fetch-atlassian-data/scripts/atlassian.py jira get PROJ-123 --output markdown
py -3 skills/fetch-atlassian-data/scripts/atlassian.py jira search "project = PROJ ORDER BY updated DESC" --limit 3 --output markdown
py -3 skills/fetch-atlassian-data/scripts/atlassian.py confluence search "test page" --limit 3 --output markdown
py -3 skills/fetch-atlassian-data/scripts/atlassian.py confluence fetch 123456789 --output markdown
```

Use `--output json` for AI-agent processing.

When running outside the repository root, pass the local file explicitly:

```text
[PYTHON, PATH_TO_SCRIPT, OPERATION_ARGUMENTS, "--env-file", "PATH_TO_REPOSITORY/.env"]
```

Pass arguments as an argument vector when an agent or automation framework supports it. This avoids operating-system-specific shell quoting.

## 5. Use it with an AI agent

Give the agent the task and scope, not the credential:

```text
Use $fetch-atlassian-data to retrieve issue PROJ-123 and summarise the verified facts, evidence gaps and open decisions. Use the repository's approved local configuration. Do not display credentials or modify Jira.
```

The agent should retrieve only the requested evidence. Do not grant broad project or space access merely to simplify a query.

## Troubleshooting

### Missing local configuration

Confirm that:

- the file is named exactly `.env`;
- the command is running from the repository root, or `--env-file` points to it;
- required variable names are present;
- values are not only whitespace.

The tool reports missing variable names but never prints their values.

### HTTP 401

The credential or authentication method was rejected. Check the locally configured account, token, expiry and deployment-supported authentication method. Do not share the credential value.

### HTTP 403

Authentication succeeded but the account may not have permission for the requested project, issue, space or page. Request only the minimum approved read access.

### HTTP 404

Verify the Jira or Confluence base URL and the issue key or page ID. A `404` does not prove that the content was deleted; some deployments conceal inaccessible content.

### HTTP 429

The deployment rate-limited the request. Respect `Retry-After`, reduce the result limit or query breadth, and retry later.

### TLS or network failure

Verify VPN, proxy and certificate requirements with the organisation. Do not disable TLS certificate validation.

## Security check

Before committing or sharing changes:

1. Run `git status --short`.
2. Confirm `.env` is absent.
3. Search staged changes for private URLs, account details, tokens and retrieved content.
4. Revoke the token immediately if it was exposed.
