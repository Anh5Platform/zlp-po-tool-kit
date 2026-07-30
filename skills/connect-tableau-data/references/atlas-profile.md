# Atlas deployment profile

Use this profile only for the organisation-approved Atlas deployment described
by the supplied July 2026 guideline. Confirm with the current Tableau MCP
maintainer before changing any version.

## Compatibility

The documented deployment runs Tableau Server 2023.1.5 with REST API 3.19.
Use the internally supplied compatibility image:

```text
tableau-mcp:1.12.4-atlas-custom
```

The private repository bundles this archive:

```text
assets/tableau-mcp-1.12.4-atlas-custom.docker.tar
```

Do not use an upstream `latest` package or image for this profile. The guideline
states that newer releases call REST APIs that are incompatible with this Atlas
version.

The bundled archive is a `linux/arm64` image for Apple Silicon and other ARM64
Docker hosts. Verify it against the adjacent `.sha256` file before loading it.
For Intel/AMD64 or another architecture, obtain a matching approved build from
the organisation-approved maintainer. Do not emulate or silently substitute an
incompatible image in a shared or production setup.

This custom build adds exact-match filters to `get-view-data` and the
`export-view-crosstab` tool. Crosstab selection works for published view LUIDs
or exact published view names. Atlas REST API 3.19 still returns only the first
worksheet for a dashboard and cannot address a hidden embedded worksheet.

## Connection values

Use the organisation-approved network or VPN and the following documented
values:

```text
SERVER=https://atlas.vng.com.vn
SITE_NAME=ZLPDataServices
TRANSPORT=http
PORT=3927
```

The local MCP endpoint is:

```text
http://127.0.0.1:3927/tableau-mcp
```

Each user must create a separate Tableau PAT from their own account. The PAT
inherits that account's permissions. Do not share a PAT between users or
concurrent clients.

## Example setup

Run from the skill directory on each person's own device. Each person chooses a
local non-identifying profile label and enters both PAT name and secret only at
the local prompts:

```text
python3 scripts/tableau_mcp.py configure \
  --atlas \
  --profile user-a \
  --local-single-user

python3 scripts/tableau_mcp.py deploy \
  --profile user-a \
  --image tableau-mcp:1.12.4-atlas-custom \
  --image-archive assets/tableau-mcp-1.12.4-atlas-custom.docker.tar

python3 scripts/tableau_mcp.py doctor --profile user-a
python3 scripts/tableau_mcp.py client-config --profile user-a
```

Profiles separate local configuration but are not a security boundary. Do not
run PAT mode as a service for multiple OS users; shared, remote, or production
use requires OAuth or another approved control.

Do not commit the generated environment file, PAT, or retrieved data. Keep the
bundled internal image archive only in this approved private repository.
