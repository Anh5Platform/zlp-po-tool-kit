# Optional Integration Setup Guide

Use this guide only after the user explicitly asks to prepare an integration. Keep service configuration local to the user's machine or approved secret manager.

## Safety rules

- Never ask the user to paste an API key, token, password, or private endpoint into chat, a skill file, Git, or a command that may be logged.
- Never commit `.env` files or secret-store exports. Ensure local environment files are Git-ignored and accessible only to the user.
- Ask before installing software, cloning a repository, copying tooling, changing environment configuration, or making a network request.
- Use least privilege. Prefer service tokens limited to the required read-only scope and revoke unused tokens.
- Do not include account emails, project keys, spaces, search results, customer data, or internal URLs in portable memory.

## Integration discovery

Ask for the integration name, intended job, and an optional user-approved local tool or setup-document path. Inspect that path before proposing commands.

If compatible tooling already exists, reuse it rather than copying its binaries or source into this repository. For example, a user may approve a local Jira or Confluence tool directory from another workspace. Confirm its platform, maintenance owner, configuration contract, and safe read-only command before use.

If no tooling exists, provide a setup plan. Do not silently clone a Git repository or install a dependency.

## Credential inventory

Before a user creates a token, create a non-secret inventory for every selected service:

| Service | Intended job | Required configuration names | Credential acquisition | Configuration target | Minimum validation |
|---|---|---|---|---|---|
| Jira | Read a named issue or bounded JQL query | `JIRA_URL`, `JIRA_API_TOKEN`; optionally `JIRA_EMAIL` or `JIRA_USERNAME` | User creates their own personal access token in the approved Jira profile flow | Repository-root Git-ignored `.env`, or an explicit environment file passed to the CLI | Retrieve one permitted issue or a bounded query |
| Confluence | Search or retrieve a named page | `CONFLUENCE_URL`, `CONFLUENCE_API_TOKEN`; optionally `CONFLUENCE_EMAIL` or `CONFLUENCE_USERNAME` | User creates their own API key in the approved Confluence personal-settings flow | Repository-root Git-ignored `.env`, or an explicit environment file passed to the CLI | Search a narrow permitted term or retrieve one permitted page |
| Tableau | Discover permitted Tableau views and metadata | Tableau server, site, `PAT name`, `PAT secret` | User creates their own personal access token in the approved Tableau account-settings flow | The protected per-user Tableau profile created by the Tableau setup helper; never a repository file | Run the helper's `doctor`, then one permitted metadata discovery call |
| Jupyter | Run approved Jupyter-based analysis tooling | `JUPYTERHUB_TOKEN` | User creates a personal API token through the approved JupyterHub token flow | Protected environment of the Codex/MCP process that launches the Jupyter connector | Connector readiness check with no broad data retrieval |
| PME | Use the approved data-platform bridge | `PME_TOKEN` | User requests a token through the designated internal data-platform support path | Protected environment of the Codex/MCP process that launches the PME bridge | Bridge readiness check; never return the token |

Record the status of each row as `ready`, `needs local configuration`, or `blocked`. Record neither token values nor private URLs in the portable profile, ticket, Git history, or chat transcript.

## ZaloPay token acquisition guidance

When an approved ZaloPay integration is selected, guide the user to obtain their own credential locally:

1. **Jira:** in the user's profile, open the Personal Access Tokens area and create a token with the minimum read access required.
2. **Confluence:** in the user's personal settings, open the API-key configuration and add a key with the minimum read access required.
3. **Tableau:** in the user's account settings, create a Personal Access Token. The user chooses a non-identifying PAT name and copies the secret directly into the local helper prompt; the secret may be shown only once.
4. **Jupyter:** use the organisation-approved JupyterHub token page to request a new personal API token with the scopes required by the connector.
5. **PME:** request a personal token from the designated internal data-platform support path; do not use a colleague's token.

The exact hostnames, UI labels, access policies, token expiry, and support contacts are organisation configuration. Obtain them from the current approved ZaloPay documentation or the user's authorised local configuration; do not hardcode them into a portable skill.

## Local configuration contract

If the organisation provides a single user-private global `.env`, it may be the source of secret values only when the approved local launcher explicitly loads it into the relevant process. It must be Git-ignored, restricted to the current user, and never opened or echoed by an agent.

Do not assume a single `.env` is read by every component:

- The repository's Atlassian CLI loads the current repository's `.env` or an explicitly selected `--env-file`.
- The Jupyter and PME connectors require their variables in the protected environment of the process that starts the MCP servers.
- The Tableau setup helper prompts locally and writes a protected, per-user profile outside the repository.

Use the service-specific target in the inventory. If a team-maintained global environment file is expected to populate all of these locations, first verify its path, permissions, loader, and process inheritance with the approved local tooling. Do not copy a secret between stores or change a connector's configuration contract without that verification.

## Jira and Confluence configuration

Configure credentials directly in the user's local secret manager or Git-ignored environment file. Common variables for compatible tooling are:

```text
JIRA_URL
JIRA_API_TOKEN
CONFLUENCE_URL
CONFLUENCE_EMAIL
CONFLUENCE_API_TOKEN
```

Variable names are a configuration contract, not values to request or store. Verify the exact variables and supported authentication method against the selected tool's documentation before setup.

Use a distinct local configuration per environment when necessary. Restrict it to the user, for example with file permissions appropriate to the operating system.

## Readiness check

Before a live request, confirm:

1. The user approved the integration and the specific operation.
2. The tool path or connector and its configuration requirements are known.
3. The credential is locally available without exposing its value.
4. The first operation is scoped, read-only, and avoids broad searches or sensitive content.
5. The output will be redacted before it is shared outside the user's environment.

Report only `ready`, `needs local configuration`, or `blocked`, plus the next safe action. Do not make integration setup a prerequisite for portable AI onboarding.
