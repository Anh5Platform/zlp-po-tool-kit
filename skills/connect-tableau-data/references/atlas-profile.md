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

Run from the skill directory and enter the secret only at the hidden prompt:

```text
python3 scripts/tableau_mcp.py configure \
  --server https://atlas.vng.com.vn \
  --site ZLPDataServices \
  --pat-name YOUR_PAT_NAME \
  --local-single-user

python3 scripts/tableau_mcp.py deploy \
  --image tableau-mcp:1.12.4-atlas-custom \
  --image-archive assets/tableau-mcp-1.12.4-atlas-custom.docker.tar

python3 scripts/tableau_mcp.py doctor
python3 scripts/tableau_mcp.py client-config
```

Do not commit the generated environment file, PAT, or retrieved data. Keep the
bundled internal image archive only in this approved private repository.
