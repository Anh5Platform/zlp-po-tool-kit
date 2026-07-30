---
name: connect-tableau-data
description: Set up, connect to, troubleshoot, and use a local Tableau MCP server to discover permitted workbooks, dashboards, views, and data sources and perform evidence-based read-only analysis. Use when an agent needs to configure Tableau MCP, connect an MCP client, verify access, retrieve Tableau data or dashboard images, or diagnose Tableau MCP authentication, compatibility, network, and permission errors.
license: MIT
---

# Connect Tableau Data

Connect an AI client to a local Tableau MCP server and analyse only the Tableau
content that the authenticated user may view.

## Requirements

Require:

- Python 3.9 or newer and Docker;
- network access to the target Tableau Server;
- an organisation-approved Tableau MCP image or image archive;
- the Tableau Server URL and site content URL/name;
- a Personal Access Token (PAT) with minimum required read access; and
- an MCP-capable client that supports Streamable HTTP.

Never request a PAT secret in chat or place it in a command argument, commit,
example, log, or analysis output. Ask the user to enter it locally at the hidden
prompt created by `scripts/tableau_mcp.py configure`.

For the documented Atlas deployment profile and its compatibility constraint,
read [Atlas profile](references/atlas-profile.md). For the portable setup,
installation, and client configuration sequence, read
[setup reference](references/setup.md).

When working from a clone of the full repository, also follow the root
`TABLEAU_MCP_SETUP.md` entry point. It gives an AI client a device-portable,
step-by-step setup contract without changing this core skill workflow.

## Workflow

### 1. Confirm scope and evidence needs

Obtain the Tableau environment, workbook/dashboard or business question, required
time range and dimensions, and intended decision. Separate:

- facts requested from Tableau;
- assumptions about workbook names, metric definitions, filters, and freshness;
- unknown access, lineage, or calculation details.

Do not interpret a dashboard before confirming the requested grain, filters, and
comparison period when they materially affect the result.

### 2. Set up the local MCP server

Run read-only preflight checks first:

```text
[PYTHON, "scripts/tableau_mcp.py", "preflight", "--server", TABLEAU_SERVER,
 "--image", IMAGE_NAME, "--image-archive", OPTIONAL_ARCHIVE_PATH]
```

Omit values that are not known yet. Resolve failed Python, Docker, URL, image,
or archive checks before configuration.

Run the helper with an argument vector from the skill directory:

```text
[PYTHON, "scripts/tableau_mcp.py", "configure", "--server", TABLEAU_SERVER,
 "--site", SITE_NAME, "--pat-name", PAT_NAME, "--local-single-user"]
```

The command prompts for the PAT secret without echo and stores the local
credential outside the repository with owner-only permissions where supported.
Do not display or read back that file.

For the Atlas profile, or when distributing the setup to several people, use a
non-identifying local profile label and let each person enter their own PAT name
and secret on their own device at the local prompts:

```text
[PYTHON, "scripts/tableau_mcp.py", "configure", "--atlas",
 "--profile", LOCAL_PROFILE, "--local-single-user"]
```

Every non-default profile has a separate credential file, container name,
loopback port, and MCP client name. Pass the same `--profile` to `deploy`,
`doctor`, `client-config`, and operational commands. A profile isolates local
configuration; it never broadens the Tableau permissions inherited from that
person's PAT. Profiles are not a security boundary. Keep this mode local to one
trusted OS user; a shared device, remote endpoint, or production service
requires OAuth or another approved control.

Start the approved image:

```text
[PYTHON, "scripts/tableau_mcp.py", "deploy", "--image", IMAGE_NAME,
 "--image-archive", OPTIONAL_ARCHIVE_PATH]
```

Omit `--image-archive` when the compatible image is already loaded. Do not
substitute `latest` for a deployment-specific compatibility image.

Run `doctor` and resolve every failed required check:

```text
[PYTHON, "scripts/tableau_mcp.py", "doctor"]
```

Do not expose the MCP port beyond loopback. Treat
`DANGEROUSLY_DISABLE_OAUTH=true` as acceptable only for an approved,
local, single-user deployment. Require OAuth or another approved control for
shared, remote, or production use.

### 3. Connect the MCP client

Generate the client fragment:

```text
[PYTHON, "scripts/tableau_mcp.py", "client-config"]
```

Add the returned Streamable HTTP URL to the client's MCP settings and restart or
reload the client when required. Never add credentials to the client fragment;
the local MCP container reads them from its protected environment file.

If the current agent cannot register or discover the MCP server, stop after
providing the exact client configuration and state that connection remains a
manual prerequisite. Do not claim that Tableau is connected without listing or
calling at least one live Tableau MCP tool.

### 4. Discover before reading

Inspect the connected MCP server's available tool names and schemas. Tool names
vary by server version; map capabilities instead of inventing names:

1. list/search workbooks;
2. inspect workbook views or dashboards;
3. retrieve view metadata, image, summary data, or crosstab;
4. list or inspect related data sources; and
5. query data only when the server exposes an approved read capability.

Start with a narrow discovery call. Confirm the selected workbook, project,
view, and site when names are ambiguous. Never broaden access or bypass Tableau
permissions to make a query succeed.

### 5. Retrieve bounded evidence

Apply explicit filters, time range, dimensions, and row limits. Prefer summary
data at the smallest grain needed for the decision. Preserve:

- workbook, view, and data-source identifiers or names;
- filters and parameter values;
- retrieval time and reported data freshness;
- units, metric labels, row limits, and truncation;
- calculation or lineage notes returned by Tableau.

Use a dashboard image for visual context, not as the sole basis for exact
numbers when machine-readable summary data is available. Never infer hidden
marks, suppressed categories, or inaccessible rows.

The bundled 1.12.4 image exposes `get-view-data`,
`export-view-crosstab`, and `query-datasource`:

- `get-view-data` returns the permitted CSV rendered for one Tableau view and
  accepts exact-match `filters` plus `maxAgeMinutes`. Filter keys must be the
  exact Tableau field names. It is not proof that every underlying source row
  was returned.
- `export-view-crosstab` returns a bounded XLSX as base64. Select a published
  worksheet directly with `viewId`, or use `workbookId` and the exact
  `worksheetName` to resolve a published view. Tableau REST exports only the
  first worksheet of a dashboard and cannot select a hidden embedded
  worksheet; in that case, require the owner to publish/expose the worksheet
  and use its view LUID.
- `query-datasource` can retrieve selected fields at a requested grain only
  when VizQL Data Service and datasource API access are enabled.

For multi-value view filters, every filter field must have the same number of
values because Tableau links them positionally. Do not use view filters as
range predicates: expand an approved finite range to exact values, or use
`query-datasource` when its date-filter capability is available.

When the user explicitly needs a local CSV file, use the bounded helper after
resolving the permitted view ID:

```text
[PYTHON, "scripts/tableau_mcp.py", "export-view-data",
 "--profile", LOCAL_PROFILE, "--view-id", VIEW_ID,
 "--output", ABSOLUTE_PATH_OUTSIDE_ANY_GIT_REPOSITORY,
 "--max-bytes", APPROVED_BYTE_LIMIT]
```

The helper signs in with the selected profile, streams the CSV with a hard byte
limit, writes it owner-only where supported, and signs out. Never place the
export in this repository. Treat it as view-level CSV, not unfiltered
row-level source data. Use `query-datasource` for explicitly selected source
fields and always apply an approved row/grain limit.

### 6. Analyse and report

Report:

- **Verified facts:** directly supported by retrieved Tableau evidence;
- **Assumptions:** interpretation choices not verified in metadata;
- **Findings:** comparisons or calculations with filters and periods stated;
- **Unknowns:** access, freshness, lineage, or definition gaps;
- **Recommendation:** action and rationale, when requested;
- **Provenance:** workbook/view/data source, retrieval time, and limits.

Do not present correlation as causation. Flag small samples, partial periods,
stale extracts, missing values, filter mismatches, and totals that do not
reconcile.

## Troubleshooting

Use `status`, `logs`, and `doctor` before changing configuration. Diagnose common
failures as follows:

- `401`: verify PAT name/secret, token status, site, and image compatibility.
- `403`: verify the Tableau account's existing workbook or data-source access.
- `404` during sign-in: verify the deployment-specific image and REST API
  compatibility before changing URLs.
- connection refused: verify Docker, container state, logs, and loopback port.
- port already allocated: identify the owning local container; do not expose a
  different host interface.
- intermittent `401`: avoid sharing one PAT across concurrent clients; use a
  separate approved PAT per user/client.
- network failure: verify VPN, proxy, DNS, TLS, and direct Tableau reachability.
  Never disable TLS verification.

Use `recreate` only after the user intentionally changes the local credential or
container configuration. It replaces only the named Tableau MCP container.

## Safety and quality gate

Before returning a result, confirm:

- no credential or local environment-file content was displayed or committed;
- the endpoint is bound to `127.0.0.1`;
- the compatible image version was used;
- at least one live MCP call supports any claim that Tableau is connected;
- every finding identifies its filters, period, and source;
- access failures are not misreported as missing data; and
- retrieved customer, employee, payment, or confidential data was not copied
  into repository files or unnecessary output.

If any gate fails, state the blocker and the smallest safe next action.

For maintenance or publication, run the offline tests and the realistic cases in
[evaluation plan](references/evaluation.md). Keep the skill experimental until
it has passed a live pilot on two compatible clients.
