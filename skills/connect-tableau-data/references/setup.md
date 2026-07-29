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

```text
python3 scripts/tableau_mcp.py configure \
  --server https://tableau.example.com \
  --site SITE_CONTENT_URL \
  --pat-name YOUR_PAT_NAME \
  --local-single-user

python3 scripts/tableau_mcp.py deploy \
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
python3 scripts/tableau_mcp.py client-config
```

The output has this logical shape:

```json
{
  "mcpServers": {
    "tableau": {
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
python3 scripts/tableau_mcp.py status
python3 scripts/tableau_mcp.py logs --tail 100
python3 scripts/tableau_mcp.py stop
python3 scripts/tableau_mcp.py start
python3 scripts/tableau_mcp.py restart
```

After changing the PAT or environment configuration, deliberately replace the
single named container:

```text
python3 scripts/tableau_mcp.py recreate --image ORGANISATION_APPROVED_IMAGE
```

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
