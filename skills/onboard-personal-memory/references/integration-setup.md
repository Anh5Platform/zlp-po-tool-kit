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
