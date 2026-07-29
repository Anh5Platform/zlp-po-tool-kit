# Execution Profiles

An execution profile maps the portable workflow to an approved environment.
Keep credentials and private infrastructure outside the skill package.

## Required profile contract

Each profile must define:

| Field | Purpose |
| --- | --- |
| `profile_name` | Stable, non-secret profile identifier |
| `kernel_kind` | Local Python, remote Python, Spark, or another approved kernel |
| `source_kind` | File, SQL warehouse, HDFS, object storage, or approved API |
| `read_only_proof` | How the operator knows execution cannot mutate the source |
| `classification_source` | Approved catalogue or data owner for field classifications |
| `max_query_seconds` | Execution timeout |
| `max_export_rows` | Hard CSV row limit |
| `max_export_bytes` | Hard estimated CSV byte limit |
| `cleanup_policy` | Whether task-created compute must stop |
| `artifact_delivery` | Safe local path or approved transfer capability |

Profiles must not place credential values in notebooks, prompts, query plans,
logs, output files, or manifests.

Start from [`assets/execution-profile.example.json`](../assets/execution-profile.example.json)
and validate it with:

```bash
python3 scripts/validate_execution_profile.py execution-profile.json
```

## Profile A — Local Python

Use for approved local, non-PII files.

- Verify that the source file is read-only for the task.
- Read headers and file metadata before loading rows.
- Require approved non-PII classification for every accessed column.
- Use chunked aggregation when the source may exceed memory.
- Apply the same CSV output limits as remote profiles.

## Profile B — Remote Jupyter

Use when a connector can execute code and inspect kernel state.

- Keep connector setup outside the skill.
- Reuse a healthy kernel.
- After a timeout, inspect state before creating another kernel.
- Keep credentials in the connector or environment secret store.
- Return `BLOCKED_CAPABILITY` when kernel state or artifact delivery cannot be
  verified safely.

## Profile C — Spark or distributed data

Use for partitioned data and remote aggregation.

- Discover partitions through the approved catalogue or filesystem API.
- Select partitions and approved fields before reading data.
- Run counts and validation on the distributed engine.
- Do not call driver collection functions before export limits pass.
- Do not write multiple CSV parts as a workaround for an oversized result.
- Keep encryption, proxy, library, queue, endpoint, and credential settings in
  a private adapter.

## Private execution profile reference

An organisation-specific adapter may extend a profile with:

- connector or kernel setup;
- private endpoint and network configuration;
- encryption or decryption libraries;
- approved data catalogue integration;
- credential injection through a secret store;
- environment-specific error recovery.

The private adapter must not weaken the public rules. In particular, it cannot
permit PII fields, unknown classifications, partial CSV output, credential
logging, or writes to source systems.

## Default limits

When a profile does not provide approved limits, use conservative defaults:

```json
{
  "max_query_seconds": 300,
  "max_export_rows": 100000,
  "max_export_bytes": 26214400
}
```

These are safety defaults, not performance claims. A profile owner may choose
lower limits. Increasing a limit requires an explicit profile change and a new
validation run; it is not an in-conversation override.
