# Credential onboarding

Keep credential acquisition separate from query planning. The user authenticates through approved
surfaces and enters values only into hidden local or remote prompts.

## Jupyter token

1. Open the organisation-approved JupyterHub sign-in page in the user's browser.
2. Sign in normally.
3. Open the token-management page named by the local cluster configuration. Deployments may use a
   user API-token page, an account settings page, or an administrator-managed flow; do not invent a
   route when the configured guide is absent.
4. Create a token with only the scope and lifetime required by the approved connector.
5. Run `scripts/configure_credentials.py --jupyter-only`.
6. Paste the token into the hidden terminal prompt, never into chat.
7. Restart or reload the Jupyter connector if it reads credentials only at process startup.
8. Run `scripts/check_readiness.py`, then perform a harmless kernel check.

On `401` or `403`, stop and tell the user to refresh the Jupyter credential through the same
approved flow. Do not retry the same value.

## PME token

1. Open the PME token-management surface named by the private cluster configuration.
2. Authenticate and create or refresh the token under the user's own identity.
3. Choose the configured secret mode:

   - `connector_env`: run `scripts/configure_credentials.py --pme-only`; the approved connector
     injects `PME_TOKEN` into the remote kernel environment. The legacy alias
     `ZLP_PME_TOKEN` may be accepted during migration.
   - `remote_secret_file`: use a JupyterLab terminal and an approved hidden-input setup procedure
     to place the credential in the configured remote mode-0600 file. Never type the value into a
     notebook cell or a visible shell command.

4. Verify only that the remote process can find the configured secret. Do not display it.
5. Use the token through Hadoop configuration after Spark starts.

If the connector cannot inject a secret and the remote environment has no approved secret-file
mechanism, return `BLOCKED_SECRET_INJECTION`.

## Local secret file

The helper stores credentials in:

```text
~/.config/zalopay/jupyterhub.env
```

It uses these keys:

```dotenv
JUPYTERHUB_TOKEN=<hidden value>
PME_TOKEN=<hidden value>
```

The file must be owned by the user and have mode `0600`. Never commit it, attach it, log it, or
include it in a diagnostic bundle.

## What the skill may say

Allowed:

- which credential category is missing or expired;
- which approved portal or local helper the user should open;
- whether the secret file exists and has safe permissions; and
- whether the connector must be restarted.

Forbidden:

- requesting the value in chat;
- printing any part of the value;
- embedding the value in a URL, notebook cell, query, JSON handoff, manifest, or log;
- copying a local PME value into generated code; and
- diagnosing by dumping process environments.
