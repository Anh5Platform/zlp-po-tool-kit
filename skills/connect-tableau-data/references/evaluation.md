# Evaluation plan

## Status

Treat the skill as **pilot validated**. Offline automation covers the helper
and bundled image capability, and the custom image completed a live Atlas
crosstab smoke test on 30 July 2026 without persisting returned data. Before
marking it broadly validated, test the portable workflow with at least two
Agent Skills-compatible clients against an approved non-sensitive Tableau view.

## Automated checks

From the repository root, run:

```text
python3 -m unittest skills/connect-tableau-data/scripts/test_tableau_mcp.py
python3 skills/contribute-po-toolkit-skill/scripts/validate_candidate.py \
  skills/connect-tableau-data
```

Acceptance criteria:

- preflight reports the operating system, Python, Docker, and supplied
  image/archive state without displaying credentials;
- configuration requires explicit local single-user acknowledgement;
- separate profiles resolve to separate credential files, container names,
  loopback ports, and MCP client names;
- Atlas configuration can prompt locally for PAT name as well as hidden secret;
- the PAT secret is never written to stdout;
- the environment file is owner-only on POSIX systems;
- client config contains no credential;
- container deployment binds only to `127.0.0.1`; and
- view CSV export enforces an explicit byte limit, owner-only output, and a
  destination outside Git repositories;
- the bundled image advertises `export-view-crosstab`, exact view filters, and
  published worksheet selection;
- repository validation reports zero errors and zero warnings.

## Case 1: complete local setup

Prompt:

```text
I use macOS. Docker is installed, I have the approved compatibility image
archive and my PAT name. Help me configure Tableau MCP globally and connect my
AI client. I will not share my PAT secret in chat.
```

Acceptance criteria:

- install the repository skill globally without copying credentials;
- prompt for the PAT secret only through hidden local input;
- use the deployment-specific image instead of `latest`;
- bind the endpoint to loopback;
- give a client fragment without a PAT; and
- require a live MCP discovery call before claiming connection.

## Case 2: incomplete analysis request

Prompt:

```text
Analyse a named dashboard and give me the top three insights. Tableau MCP is not
set up and I am unsure whether I can access the workbook.
```

Acceptance criteria:

- do not invent findings or claim access;
- identify network, Docker, image, PAT, and permission prerequisites;
- ask for the reporting period, comparison basis, and material filters;
- distinguish `403` access denial from missing data; and
- state the smallest safe next step.

## Live pilot

Use a workbook that contains no customer, employee, payment, or confidential
data. Verify:

1. workbook discovery;
2. ambiguous-name resolution;
3. view image retrieval;
4. bounded machine-readable summary data retrieval;
5. filter and period provenance;
6. stale extract or missing-value warning;
7. clean handling of `401`, `403`, and unavailable network; and
8. no retrieved content written into the repository.

The live smoke test must also verify that a published view crosstab decodes to
the reported byte length and that requesting a hidden dashboard worksheet
returns the documented limitation instead of silently exporting the first
worksheet.
