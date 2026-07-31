---
name: jupyterhub-hdfs-pme
description: Deprecated standalone compatibility adapter for preserved version-2 DataHub/Jupyter handoffs. Use only when explicitly invoked with an existing validated v2 artifact. Do not use for new analysis requests or inside the zalopay-data-analytics plugin, whose orchestrator owns Jupyter MCP execution, authorised PII handling, sampling, validation, and delivery.
license: MIT
---

# JupyterHub HDFS PME Execution Adapter

> Deprecated compatibility boundary: this skill is not bundled by `zalopay-data-analytics`. Its
> version-2 handoff and aggregate-only privacy contract remain only for preserved independent
> workflows. Do not create a new v2 handoff to use this adapter.

Execute only an approved DataHub Explorer handoff whose Jupyter query-plan report is `PASS`.
Without those artifacts, return `BLOCKED`. Never translate the user's original prose directly into
Spark.

This adapter owns connector readiness, Spark/YARN/PME mechanics, approved-plan translation,
execution state, result summarisation, and artifact transport. `jupyter-skill` remains authoritative
for privacy, plan limits, result validation, and export permission.

## Required artifacts and capabilities

Require:

- version-2 `datahub-explorer` handoff;
- `datahub-explorer` handoff validation report with `handoff_allowed: true`;
- Jupyter execution profile and query-plan validation report with status `PASS`;
- local infrastructure config described in [cluster configuration](references/cluster-config.md);
- Jupyter connector tools that can connect, execute code, inspect kernels, and report state; and
- a remote Spark-capable kernel for HDFS sources.

Read [credential onboarding](references/credential-onboarding.md) when readiness fails. Read
[Spark runtime](references/spark-runtime.md) before initialising or recovering Spark.

Never request a token value in chat. Never place a credential value in generated code, a notebook
cell, query preview, handoff, output, manifest, or log.

## Workflow

### 1. Check local readiness

Run:

```bash
python3 scripts/check_readiness.py
```

Possible states:

- `READY`: local connector and PME secret prerequisites are present.
- `READY_REMOTE_CHECK_REQUIRED`: local setup is present; verify the configured remote secret source.
- `NEED_CONFIGURATION`: create the private infrastructure config.
- `NEED_JUPYTER_TOKEN`: follow the approved Jupyter token guide and refresh the local file.
- `NEED_PME_TOKEN`: follow the approved PME token guide or configure the remote secret source.
- `BLOCKED_PERMISSIONS`: fix secret-file permissions before continuing.

This check reports only presence, file permissions, and required next action. It never prints
credential values or private configuration.

### 2. Verify the connector and kernel

Use the available Jupyter connector to run a harmless Python environment check. Confirm kernel
identity and state without displaying environment variables.

On `401` or `403`, report the expired credential category and stop. Ask the user to refresh the
approved local credential file; never retry the same credential or request its value.

Reuse a healthy kernel. If creation or Spark startup times out, inspect state before retrying.
Never create duplicate compute blindly.

### 3. Revalidate the approved artifacts

Run the Explorer, execution-profile, and Jupyter query-plan validators again immediately before
code generation. Then run:

```bash
python3 scripts/validate_execution_spec.py \
  handoff.json handoff-validation.json query-plan-validation.json
```

Proceed only when all four gates pass and every report references the same `query_spec_hash`.

### 4. Render the exact Spark program

Run:

```bash
python3 scripts/render_pyspark.py \
  handoff.json handoff-validation.json query-plan-validation.json \
  --output approved-query.py
```

The renderer:

- reads paths, partitions, fields, filters, joins, groupings, and aggregations only from the
  approved preview;
- rejects raw rows and unsupported operations;
- selects only approved source fields;
- prunes explicit partitions;
- applies cheap filters before aggregations;
- supports plain and direct-PME read paths and blocks unsupported encryption modes; and
- includes the approved hash in the generated program.

Treat the generated file as a private execution artifact. Do not publish paths or source metadata.

### 5. Initialise Spark safely

Load private infrastructure settings locally or through the connector. On the remote kernel,
obtain the PME credential only from its configured secret source.

Apply these non-negotiable mechanics from [Spark runtime](references/spark-runtime.md):

- initialise Spark first, then set PME Parquet keys through Hadoop configuration;
- configure the approved network proxy on both driver and executor;
- inspect `applicationId` after a startup timeout;
- use the JVM FileSystem API for HDFS partition checks; and
- return `BLOCKED_CAPABILITY` when a source requires the PDP legacy wrapper; do not silently use a
  direct PME read instead.

Do not echo Spark configuration entries whose values may be private.

### 6. Probe without raw rows

For cataloged sources, trust the pinned schema and partition specification. Check only:

- requested partitions exist;
- approved columns exist on the pinned schema;
- aggregate filter cardinality is non-zero when expected; and
- the query stays within compute and output bounds.

Do not call `show`, `collect`, or row sampling for discovery. A missing or renamed column returns
`NOT_READY_SCHEMA_DRIFT`; refresh metadata through `datahub-explorer`.

### 7. Execute and preserve completeness

Execute the generated program one verified stage at a time. Keep reads, filters, joins, and
aggregations on Spark.

Track:

- approved query hash and generated-code fingerprint;
- Spark application ID;
- source and partition match counts;
- exact aggregate result count;
- estimated serialised bytes;
- truncation state; and
- execution start and finish times.

Never add an unapproved `.limit()`. Never label a limited result as complete. Do not replace a
failed query with an estimate.

### 8. Summarise and validate

Create `result-summary.json` without row values:

```bash
python3 scripts/build_result_summary.py \
  execution-metadata.json --output result-summary.json
```

Then invoke `jupyter-skill` result validation. `ERROR` and `BLOCKED` stop delivery. A warning
requires explicit approval.

### 9. Deliver

- For `chat`, return only the validated bounded aggregate rows or scalar plus source, partitions,
  grain, timezone, query hash, validation status, and limitations.
- For `csv`, create a complete CSV only when `jupyter-skill` allows it. Verify header, row count,
  columns, checksum, and manifest before delivery.

Do not split, truncate, sample, compress, or change format to evade limits. Provide an approved
Jupyter download method when direct file transfer is unavailable.

### 10. Close compute

Report whether the kernel and Spark application remain active. Follow the execution profile cleanup
policy. Do not stop a shared user session without explicit authorisation.

## Failure mapping

| Condition | State |
| --- | --- |
| Missing or mismatched approval/validation artifact | `BLOCKED_HANDOFF` |
| Jupyter authentication failure | `NEED_JUPYTER_TOKEN` |
| PME authentication failure | `NEED_PME_TOKEN` |
| Source or partition missing | `SOURCE_NOT_FOUND` |
| Column differs from pinned schema | `NOT_READY_SCHEMA_DRIFT` |
| Column-level decrypt denied | `BLOCKED_AUTHORISATION` |
| Startup timeout with unknown state | `TIMEOUT_STATE_UNKNOWN` |
| Compute or output bound exceeded | `RESOURCE_LIMIT` |
| Query did not complete | `QUERY_FAILED` |
| Result or delivery validation failed | `VALIDATION_ERROR` |

Never report a business number for any failure state.

## Final checks

- Handoff, preview, approval, query plan, generated code, and result use the same hash.
- No field, filter, join, operation, or partition was added after approval.
- No credential value entered chat, code, notebook cells, outputs, or logs.
- Result count is exact and `is_truncated` is false.
- `jupyter-skill` independently approved chat or CSV delivery.
