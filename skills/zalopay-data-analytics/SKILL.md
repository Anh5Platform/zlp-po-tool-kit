---
name: zalopay-data-analytics
description: "Orchestrate governed ZaloPay product-data analysis from a business question through metric reasoning, DataHub source selection, exact query approval, Jupyter MCP execution, result validation, and decision-ready delivery. Use for aggregate analysis, bounded row sampling, authorised PII processing, KPI design, metric diagnosis, CSV export on request, or HTML reporting on request."
---

# ZaloPay Data Analytics

Own the complete analysis lifecycle and all calls to Jupyter MCP. Delegate reasoning and catalog
work without transferring execution ownership.

## Component ownership

| Component | Owns | Must not do |
| --- | --- | --- |
| `zalopay-data-analytics` | Orchestration, approval state, authorisation, MCP/Jupyter calls, execution, validation, local materialisation, delivery | Invent domain metadata or weaken hard limits |
| `data-processing-helper` | Metric contract, MECE tree, formulas, validation plan, post-query interpretation | Select datasets or call tools |
| `datahub-explorer` | Candidate selection, exact preview, canonical hash, human approval handoff | Execute or interpret |
| `build-datahub-catalog` | Dataset identity, schema, path, partitions, event semantics, joins, classifications, freshness, domain packs | Query row data or calculate metrics |

The public plugin exposes only these four skills. Jupyter is an MCP capability configured by the
plugin, not a fifth public skill.

## Non-negotiable rules

1. Never invent a metric, dataset, event meaning, join, number, permission, or causal claim.
2. Default to a small validated aggregate result in chat.
3. Create CSV only when the user explicitly asks and the complete result fits approved row and
   byte limits. Never split, truncate, compress, sample, or change format to evade a limit.
4. Create HTML only when the user explicitly asks for an HTML report or visualisation.
5. Do not require multiple application surfaces. Use exactly the surfaces required by the
   confirmed metric contract and catalog evidence.
6. Permit bounded samples when necessary and approved. Never sample implicitly.
7. Permit PII or sensitive processing and local materialisation only when the runner returns a
   verifiable authorisation receipt covering the purpose, fields, and handling action.
8. Never expose credential values in chat, code, notebook cells, logs, previews, or artifacts.
9. Show the exact query preview and obtain human approval before every execution.

Read [workflow contract](references/workflow-contract.md) before execution and
[output contract](references/output-contract.md) before delivery.

## Workflow

### 1. Check Jupyter readiness

The plugin fixes the JupyterHub host to `http://10.60.37.95:8000`. Require only:

- `JUPYTERHUB_TOKEN`: the user's Jupyter personal token;
- `PME_TOKEN`: the user's PME token.

The MCP launcher resolves the Jupyter username from the authenticated Hub API. Do not ask the user
to configure the host or username.

If the host is unreachable, ask the user to follow:

<https://confluence.zalopay.vn/pages/viewpage.action?spaceKey=DataServices&title=User+access+Jupyter>

If authentication returns `401` or `403`, ask the user to refresh the relevant token. Never ask
them to paste a token into chat.

### 2. Frame and validate the request

Capture:

- decision, audience, business question, and analysis mode;
- population, grain, time range, timezone, comparison, and requested cuts;
- requested delivery mode, defaulting to `chat`;
- whether a bounded sample is needed and why;
- whether local materialisation is requested; and
- decision-changing open questions.

Run:

```bash
python3 scripts/validate_analysis_request.py analysis-request.json
```

### 3. Obtain the reasoning contract

Ask `data-processing-helper` for:

- `metric_contract`;
- decision-linked `mece_tree`;
- formulas;
- validation plan.

Validate its persisted handoff using the helper validator. Do not allow it to name a dataset or
call a connector.

### 4. Resolve governed sources and approve the query

Ask `datahub-explorer` to use `build-datahub-catalog`, bind logical fields to catalog fields, and
produce a version-2 exact query preview.

Show the preview and canonical hash. Wait for human approval. Any change to sources, snapshots,
partitions, fields, filters, joins, operations, sample policy, limits, or delivery mode requires a
new preview and approval.

### 5. Verify data authorisation

For non-PII aggregate queries, normal source access is sufficient.

For any PII or sensitive field, sample, or local materialisation, require an execution
authorisation receipt with:

- authenticated runner principal;
- execution profile;
- permitted purpose;
- allowed classifications and field names;
- allowed actions (`query`, `sample`, `local_materialization`);
- issue and expiry timestamps;
- receipt identifier and evidence source.

The receipt must bind the approved query hash. A successful read alone does not prove local
materialisation permission.

### 6. Execute through Jupyter MCP

Call only the installed `jupyter` MCP tools. Reuse a healthy kernel. Translate only the approved
preview into code.

For Spark/HDFS:

- prune partitions first;
- select only approved fields;
- apply filters before joins and aggregation;
- set PME keys through Hadoop configuration after Spark session creation;
- keep heavy processing on the remote engine;
- use the JVM FileSystem API for HDFS checks;
- inspect kernel/application state after timeouts before retrying.

For a bounded sample, apply the approved limit on the remote engine and keep it local-only. Do not
present the sample as a complete result.

Track query hash, code fingerprint, source counts, result counts, byte estimate, truncation state,
timestamps, kernel/application identity, and cleanup state.

### 7. Validate

Run the helper's validation plan plus deterministic gates:

- exact source and query-hash match;
- schema/type, partition, grain, uniqueness, null, duplicate, and join checks;
- numerator/denominator, totals, percentages, and comparison reconciliation;
- result completeness and no hidden truncation;
- authorisation receipt coverage for restricted data, sampling, and materialisation;
- output row and byte limits.

Do not report a business number from failed or incomplete execution.

### 8. Interpret and deliver

Return the validated result package to `data-processing-helper` for interpretation. Keep observed
facts, inference, alternatives, recommendation, and caveats separate.

Delivery routing:

- `chat`: default; small aggregate table or scalar only; never raw PII.
- `csv`: only on explicit request; complete output only; may contain authorised restricted data
  only when local materialisation is allowed.
- `html`: only on explicit request; create from validated results; restricted data requires
  explicit local materialisation permission.

Validate lifecycle state before delivery:

```bash
python3 scripts/validate_analysis_state.py analysis-state.json
```

## Status vocabulary

- `NEEDS_CLARIFICATION`
- `READY_FOR_SOURCING`
- `NOT_READY`
- `AWAITING_CONFIRMATION`
- `BLOCKED_CAPABILITY`
- `BLOCKED_AUTHORIZATION`
- `BLOCKED_OUTPUT_LIMIT`
- `QUERY_FAILED`
- `READY_WITH_GAPS`
- `READY`

## Release validation

Run deterministic unit tests, cross-skill contract tests, plugin validation, and a secret scan.
Label network execution paths separately from offline validation. Do not claim a live path passed
unless the exact installed plugin and MCP configuration completed that path.
