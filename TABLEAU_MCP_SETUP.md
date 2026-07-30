# Tableau MCP portable setup

This is the entry point for an AI client helping one user set up their own
loopback-only Tableau MCP Docker container after pulling this repository.

## Instructions for the AI client

Read this file and
`skills/connect-tableau-data/SKILL.md` completely before acting. Use
`skills/connect-tableau-data/scripts/tableau_mcp.py` for deterministic setup
instead of rewriting Docker commands.

Follow these rules:

1. Detect the user's operating system and available Python command.
2. Run read-only preflight checks before changing the machine.
3. Ask only for a non-identifying local profile label, server URL, site name,
   approved image name, and optional image archive path.
4. Never ask the user to paste a PAT name or secret into chat. Let the user
   enter the PAT name and hidden secret directly into the helper's local
   prompts.
5. Never print, inspect, summarise, upload, or commit the generated credential
   file.
6. Never install unapproved packages, pull an unapproved Docker image, use
   `latest`, expose the MCP port beyond `127.0.0.1`, or disable TLS validation.
7. Ask before replacing an existing container or configuration.
8. Do not claim success until `doctor` passes and the AI client completes one
   live Tableau MCP discovery call.

## User prerequisites

Confirm these before setup:

- Python 3.9 or newer;
- Docker Desktop or Docker Engine approved for the device;
- network or VPN access to the Tableau Server;
- a Tableau account and personal access token (PAT) with minimum read access;
- an organisation-approved Tableau MCP image or archive; this private
  repository bundles the Atlas-compatible `linux/arm64` archive; and
- an AI client that supports MCP over Streamable HTTP.

The repository does not distribute Docker, credentials, or retrieved Tableau
data. It includes one approved Atlas-compatible `linux/arm64` MCP image archive
for organisation-internal use. Do not copy that archive to a public repository.

## Step 1: choose the Python command

Use:

- macOS or Linux: `python3`
- Windows PowerShell: `py -3`

If neither command reports Python 3.9 or newer, stop and give the user their
organisation-approved Python installation path.

## Step 2: run preflight

From the repository root, run:

### macOS or Linux

```bash
python3 skills/connect-tableau-data/scripts/tableau_mcp.py preflight
```

### Windows PowerShell

```powershell
py -3 skills/connect-tableau-data/scripts/tableau_mcp.py preflight
```

If the user already knows the approved image and archive, include them:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "preflight",
 "--server", TABLEAU_SERVER, "--image", APPROVED_IMAGE,
 "--image-archive", ABSOLUTE_ARCHIVE_PATH]
```

Resolve failed checks before continuing. Installing or starting Docker may
require the user or a device administrator; do not bypass device policy.

For the bundled Atlas image on an ARM64 device, use:

```text
APPROVED_IMAGE=tableau-mcp:1.12.4-atlas-custom
IMAGE_ARCHIVE=skills/connect-tableau-data/assets/tableau-mcp-1.12.4-atlas-custom.docker.tar
```

Verify the archive before loading it:

```bash
shasum -a 256 -c skills/connect-tableau-data/assets/tableau-mcp-1.12.4-atlas-custom.docker.tar.sha256
```

On Windows, compare `Get-FileHash -Algorithm SHA256` with the value in the
`.sha256` file. Stop if the checksum differs.

If Docker is not installed, stop automation and direct the user to the
organisation-approved installation route and the matching official guide:

- macOS: <https://docs.docker.com/desktop/setup/install/mac-install/>
- Windows: <https://docs.docker.com/desktop/setup/install/windows-install/>
- Linux: <https://docs.docker.com/engine/install/>

Have the user or device administrator review platform requirements,
organisation policy, and Docker licensing, complete the installation, start the
daemon, and then rerun preflight. Do not download an installer, accept licence
terms, request administrator privileges, or change WSL/Hyper-V/device policy on
the user's behalf without explicit authorisation.

## Step 3: install the portable skill

For Codex, run from the repository root:

### macOS or Linux

```bash
python3 skills/connect-tableau-data/scripts/install_skill.py
```

### Windows PowerShell

```powershell
py -3 skills/connect-tableau-data/scripts/install_skill.py
```

macOS and Linux use a global user symlink by default, so later `git pull`
updates apply immediately. Windows uses a copy by default; after pulling an
update, run the installer again with `--replace`.

For another Agent Skills-compatible product, pass that product's recognised
skills directory:

```text
[PYTHON, "skills/connect-tableau-data/scripts/install_skill.py",
 "--target-dir", ABSOLUTE_SKILLS_DIRECTORY]
```

Do not guess a product-specific directory. If the AI client cannot confirm it,
keep using the skill directly from this repository.

## Step 4: configure credentials locally

Use the environment-specific values supplied by the user or approved profile.
When distributing the setup to several people, give each person a
non-identifying `LOCAL_PROFILE` on their own device. The helper then separates
credential file, container name, loopback port, and MCP client name. Profiles
are convenient isolation for one trusted OS user, not a multi-user security
boundary. A shared device, remote endpoint, or production service requires
OAuth or another approved control.

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "configure",
 "--server", TABLEAU_SERVER, "--site", SITE_NAME,
 "--profile", LOCAL_PROFILE, "--local-single-user"]
```

The helper prompts locally for the PAT name and then the PAT secret without
echo. It stores them outside the repository. The AI must not read the resulting
file. On a shared Windows device, the user or device administrator must confirm
that the file is accessible only to that Windows account; POSIX `chmod 600`
semantics do not apply to Windows ACLs.

For the documented Atlas compatibility profile, use:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "configure",
 "--atlas", "--profile", LOCAL_PROFILE, "--local-single-user"]
```

The bundled archive supports ARM64. On Intel/AMD64 or another architecture,
obtain a matching approved archive from the internal maintainer. Do not
substitute an upstream or `latest` image.

## Step 5: deploy the user's container

First compare the Docker host architecture with the archive:

```bash
docker info --format '{{.Architecture}}'
```

The bundled archive supports `arm64` only. Do not load it on `amd64`. Obtain a
matching approved image from the internal maintainer instead.

To load the bundled archive from the repository root:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "deploy",
 "--profile", LOCAL_PROFILE,
 "--image", "tableau-mcp:1.12.4-atlas-custom",
 "--image-archive",
 "skills/connect-tableau-data/assets/tableau-mcp-1.12.4-atlas-custom.docker.tar"]
```

When loading another approved archive:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "deploy",
 "--profile", LOCAL_PROFILE,
 "--image", APPROVED_IMAGE, "--image-archive", ABSOLUTE_ARCHIVE_PATH]
```

When the approved image is already loaded:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "deploy",
 "--profile", LOCAL_PROFILE,
 "--image", APPROVED_IMAGE]
```

If the named container already exists, inspect it with `status`. Use `start`
when the existing configuration is still correct. Use `recreate` only after the
user explicitly confirms replacement.

## Step 6: verify the local MCP server

Run:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "doctor",
 "--profile", LOCAL_PROFILE]
```

Required results:

- Docker client and daemon are available;
- protected local configuration is complete;
- configuration permissions are restricted where supported;
- the container publishes only on loopback; and
- the MCP endpoint is reachable.

A GET request may return a method or session HTTP error. That still proves the
endpoint is reachable because the MCP client establishes its session via POST.

## Step 7: connect the AI client

Generate a credential-free client fragment:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py",
 "client-config", "--profile", LOCAL_PROFILE]
```

Add the returned server to the current AI client's MCP settings using
Streamable HTTP, then reload or restart the client when required. Client menus
and config locations vary; use the client's supported settings workflow rather
than guessing or editing unrelated configuration.

The logical configuration is:

```json
{
  "mcpServers": {
    "tableau-LOCAL_PROFILE": {
      "type": "http",
      "url": "http://127.0.0.1:3927/tableau-mcp"
    }
  }
}
```

## Step 8: prove end-to-end access

After the client discovers the Tableau MCP tools:

1. list the workbooks the authenticated user may view;
2. select one non-sensitive workbook unambiguously;
3. retrieve a permitted view or its metadata; and
4. report the live tool call and result without exposing retrieved confidential
   data.

Only then state that setup is complete.

## Step 9: retrieve permitted data

The image exposes:

- `get-view-data` for CSV rendered from one permitted published view, with
  exact-match `filters` and `maxAgeMinutes`;
- `export-view-crosstab` for a bounded base64 XLSX, selected by published
  `viewId` or exact `workbookId` plus `worksheetName`; and
- `query-datasource` for selected datasource fields when VizQL Data Service and
  datasource API access are enabled.

Use explicit filters, periods, fields, grain, and row limits. Do not describe a
view CSV as complete row-level source data.

Tableau links multiple view-filter values positionally, so all filter arrays
must have the same length. The official REST API exports only the first
worksheet for a dashboard. Selecting another worksheet requires that worksheet
to be published/exposed as its own view LUID; a hidden embedded worksheet cannot
be selected by name.

When the user explicitly requests a local CSV, first resolve the permitted view
LUID through MCP, then run:

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py",
 "export-view-data", "--profile", LOCAL_PROFILE,
 "--view-id", VIEW_LUID,
 "--output", ABSOLUTE_CSV_PATH_OUTSIDE_ANY_GIT_REPOSITORY,
 "--max-bytes", APPROVED_BYTE_LIMIT]
```

The helper signs in with that person's PAT, enforces the byte limit, writes the
file owner-only where supported, and signs out. The output remains sensitive
local data and must not be committed.

## Troubleshooting commands

```text
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "status",
 "--profile", LOCAL_PROFILE]
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "logs",
 "--profile", LOCAL_PROFILE, "--tail", "100"]
[PYTHON, "skills/connect-tableau-data/scripts/tableau_mcp.py", "restart",
 "--profile", LOCAL_PROFILE]
```

Diagnose `401`, `403`, image compatibility, port conflicts, VPN/network, and
container errors using the skill's troubleshooting section. Never treat an
access denial as proof that data does not exist.
