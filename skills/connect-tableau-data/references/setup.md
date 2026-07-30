# Portable setup and installation

When the full repository is available, start with the root
`TABLEAU_MCP_SETUP.md`. It is written as a step-by-step contract for the user's
AI client across macOS, Windows, and Linux.

Run preflight before changing local state:

```text
python3 skills/connect-tableau-data/scripts/tableau_mcp.py preflight
```

Use `py -3` instead of `python3` on Windows. Pass `--server`, `--image`, and
`--image-archive` when those values are already known.

## Install the skill

The repository copy is the source of truth. For Codex on macOS or Linux, create
a global symlink so later `git pull` updates are available immediately:

```text
python3 skills/connect-tableau-data/scripts/install_skill.py
```

On Windows the installer defaults to a copy because creating symlinks may
require additional privileges. Re-run the installer with `--replace` after
pulling an update:

```text
py -3 skills/connect-tableau-data/scripts/install_skill.py --replace
```

To install for another Agent Skills-compatible client, pass its recognised
skills directory explicitly:

```text
python3 skills/connect-tableau-data/scripts/install_skill.py \
  --target-dir /absolute/path/to/skills
```

The installer never installs Docker, the Tableau MCP image, or credentials.

## Local credential location

The helper writes `tableau.env` outside the repository:

- macOS/Linux: `${XDG_CONFIG_HOME}/tableau-mcp/tableau.env`, or the current
  user's `.config/tableau-mcp/tableau.env` when `XDG_CONFIG_HOME` is unset;
- Windows: `%APPDATA%\tableau-mcp\tableau.env`.

Override it with `--env-file` when organisation policy requires another
protected location. Do not place it inside a Git working tree.
On a shared Windows device, have the user or device administrator restrict the
file to the current Windows account; POSIX file modes do not configure Windows
ACLs.

## Configure and deploy

The simplest Atlas setup prompts locally for both PAT name and PAT secret:

```text
python3 scripts/tableau_mcp.py configure \
  --atlas \
  --profile user-a \
  --local-single-user
```

Use a non-identifying profile label. The secret prompt is hidden. A non-default
profile stores its credential under
`tableau-mcp/profiles/<profile>/tableau.env`, uses a profile-specific container
name and deterministic loopback port, and generates a matching MCP client name.
This lets the same trusted OS user isolate test identities without sharing a
PAT. It is not a security boundary: do not use PAT mode as a multi-user service
on a shared device. Each person should run it on their own device; remote,
shared, or production use requires OAuth or another approved control. On
separate devices, each person may use the backwards-compatible `default`
profile. If two profile ports collide, rerun `configure` with an explicit
unused `--port`.

For a generic Tableau environment:

```text
python3 scripts/tableau_mcp.py configure \
  --server https://tableau.example.com \
  --site SITE_CONTENT_URL \
  --pat-name YOUR_PAT_NAME \
  --profile user-a \
  --local-single-user

python3 scripts/tableau_mcp.py deploy \
  --profile user-a \
  --image ORGANISATION_APPROVED_IMAGE \
  --image-archive /optional/absolute/path/to/image.tar
```

`configure` rejects non-HTTPS Tableau server URLs and prompts for the PAT secret
without echo. `deploy` binds the same configured port on
`127.0.0.1` only.

For Atlas on an ARM64 device, the private repository includes:

```text
IMAGE=tableau-mcp:1.12.4-atlas-custom
ARCHIVE=assets/tableau-mcp-1.12.4-atlas-custom.docker.tar
CHECKSUM=assets/tableau-mcp-1.12.4-atlas-custom.docker.tar.sha256
```

Verify the checksum and confirm `docker info --format '{{.Architecture}}'`
returns `arm64` before deployment. Other architectures require a matching
approved archive from the internal maintainer.

## Client configuration

Run:

```text
python3 scripts/tableau_mcp.py client-config --profile user-a
```

The output has this logical shape:

```json
{
  "mcpServers": {
    "tableau-user-a": {
      "type": "http",
      "url": "http://127.0.0.1:3927/tableau-mcp"
    }
  }
}
```

Client setting names may vary. Use Streamable HTTP and the exact local endpoint.
A GET request may return a method or session error; that still confirms the
process and port are reachable because the MCP client initialises via POST.

## Operations

```text
python3 scripts/tableau_mcp.py status --profile user-a
python3 scripts/tableau_mcp.py logs --profile user-a --tail 100
python3 scripts/tableau_mcp.py stop --profile user-a
python3 scripts/tableau_mcp.py start --profile user-a
python3 scripts/tableau_mcp.py restart --profile user-a
```

After changing the PAT or environment configuration, deliberately replace the
single named container:

```text
python3 scripts/tableau_mcp.py recreate \
  --profile user-a \
  --image ORGANISATION_APPROVED_IMAGE
```

## Retrieve view CSV

The MCP image exposes:

- `get-view-data` for CSV rendered from a permitted published view, with
  optional exact-match `filters` and `maxAgeMinutes`;
- `export-view-crosstab` for a bounded base64 XLSX, selected by published
  `viewId` or by exact `workbookId` plus `worksheetName`; and
- `query-datasource` for selected datasource fields where VizQL Data Service
  access is enabled.

Example MCP arguments:

```json
{
  "viewId": "VIEW_LUID",
  "filters": {
    "Partner": "Tenpay",
    "Business Date": ["2026-06-15", "2026-06-16"]
  },
  "maxAgeMinutes": 1
}
```

If more than one filter contains arrays, each array must have the same length:
Tableau links values positionally. A dashboard LUID exports only its first
worksheet. To select another worksheet, it must be published/exposed as a view;
hidden embedded worksheets cannot be selected through the official REST API.

To save a permitted view CSV locally with a hard size limit:

```text
python3 scripts/tableau_mcp.py export-view-data \
  --profile user-a \
  --view-id VIEW_LUID \
  --output /approved/private/location/view.csv \
  --max-bytes 10485760
```

The output must be outside every Git repository and is written owner-only where
supported. This is the view's rendered CSV, including Tableau permissions and
view logic; it is not necessarily unfiltered row-level source data. For
row-level needs, use `query-datasource` with explicit fields, filters, grain,
and result limits, and only when the datasource owner has enabled API access.

## Limits

Pulling this repository cannot provide a usable Tableau connection by itself.
Every user still needs:

- approved network/VPN access;
- a Tableau account and personal PAT;
- Docker;
- the bundled ARM64 MCP image or a compatible image supplied out of band; and
- local MCP client registration.

These prerequisites must remain per-user. The repository must never distribute
credentials or retrieved private data, and the bundled internal image must stay
inside the approved private repository.
