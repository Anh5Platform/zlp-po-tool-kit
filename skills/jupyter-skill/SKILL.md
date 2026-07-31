---
name: jupyter-skill
description: Standalone portable compatibility workflow for safe, read-only, non-PII Jupyter analysis with an explicit query plan, bounded execution, deterministic validation, and CSV delivery limits. Use only when explicitly requested for an independent local or remote Jupyter workflow. Do not insert it into a plugin whose orchestrator already owns execution, sampling, authorisation, validation, and delivery.
license: MIT
---

# Jupyter Skill

Turn a product question into a validated, non-PII result through a Jupyter
kernel. Keep the workflow read-only. Do not query or output PII.

This is a standalone compatibility workflow. Do not use it as an internal
component of an orchestrated analytics plugin that already owns the execution
lifecycle.

## Required capabilities

Use a local or remote Jupyter kernel that can execute code and report kernel
state. Treat connectors, MCP tools, notebook APIs, Spark, and warehouse clients
as execution adapters rather than part of the shared workflow.

Before execution, select an execution profile from
[execution profiles](references/execution-profiles.md). If no compatible
profile is available, return `BLOCKED` with the missing capability.

## Hard rules

1. Do not query PII. Do not select, filter, join, group, sort, sample, log, or
   export a PII field.
2. Treat an unclassified field as PII. Every field must be marked `non_pii`
   by an approved catalogue or data owner.
3. Never infer `non_pii` from a field name, type, hashing, pseudonymisation,
   aggregation, or apparently harmless semantics. A derived aggregate is
   `non_pii` only when every input, filter, join key, grouping key, and cohort
   definition has approved `non_pii` evidence.
4. Block individual-scoped analysis. Removing an identifier from output,
   hashing it, or moving the person-level filter into an upstream view does not
   make the request non-PII. Do not recommend these as workarounds.
5. Keep data access read-only. Do not publish, update, delete, overwrite, or
   change source data.
6. Validate the structured query plan before generating SQL, Spark code, or
   another executable query.
7. Do not collect a result to the agent or driver before checking its row and
   estimated-byte limits.
8. When either CSV limit is exceeded, say that a CSV file cannot be created.
   Do not split, truncate, sample, compress, or silently switch formats.
9. Never request a credential in chat or place one in a notebook, query,
   output, manifest, log, or skill file.
10. Preserve facts, assumptions, unresolved questions, validation results, and
   limitations separately.

## Workflow

### 1. Frame the analysis

Capture:

- user and decision supported;
- business question;
- source and date range;
- grain and timezone;
- filters, joins, measures, and dimensions;
- expected result volume;
- analysis scope, which must be population or product level rather than an
  identifiable individual;
- CSV row and byte limits from the execution profile;
- approved classification evidence for every field.

Challenge solution bias before querying:

- What decision changes because of this result?
- Is an aggregate sufficient?
- Could a smaller date range or fewer dimensions answer the same question?
- What result would contradict the current hypothesis?

If the decision, source, grain, or field classification is unresolved, return
`BLOCKED` or ask only for the missing input.

### 2. Build and validate the query plan

Create a structured JSON plan using
[validation rules](references/validation-rules.md). Include every field used
by selection, filtering, joining, grouping, sorting, or calculation.
Do not invent `expected_output_bytes`; omit it until approved metadata or an
engine-side estimate exists.

Run:

```bash
python3 scripts/validate_execution_profile.py execution-profile.json
python3 scripts/validate_query_plan.py query-plan.json \
  --profile execution-profile.json
```

Proceed only when the validator returns `PASS`. A PII, suspicious, or
unclassified field is a hard block and cannot be overridden.

### 3. Preflight the environment

When invoked by `datahub-explorer`, require its handoff validator to return `PASS`. Confirm the
human-approved query hash matches the preview, handoff, query plan, and selected adapter. Do not
rebuild the query from the original prose or change a source, field, filter, join, partition,
aggregation, limit, or delivery mode after approval.

Confirm:

- a compatible execution profile;
- an active or creatable kernel;
- read-only source access;
- source and requested partitions exist;
- query timeout and compute budget;
- CSV row and byte limits;
- no credential value will be printed or persisted.

Reuse a healthy kernel. If kernel creation times out, inspect kernel state
before retrying. Do not create duplicate compute sessions blindly.

### 4. Probe before the full query

Use metadata or an approved data catalogue first. For an unknown source:

1. inspect partitions or date coverage;
2. inspect schema without displaying row values;
3. verify that all fields match the approved non-PII plan;
4. probe filter cardinality with an aggregate;
5. estimate output rows and bytes.

Do not use raw row samples for discovery. If PII is discovered at any point,
stop and report `BLOCKED_PII`.

### 5. Execute read-only

Apply partition pruning and select only approved fields. Apply cheap filters
before expensive parsing or joins. Keep counts and aggregations on the remote
engine.

Track:

- source and partitions;
- execution profile;
- query fingerprint or concise query summary;
- source-match count;
- result count;
- estimated CSV bytes;
- whether the result was truncated.

Never label a limited sample as a complete result.

### 6. Validate the result

Build a result summary without including row values. Run:

```bash
python3 scripts/validate_result.py result-summary.json expectations.json \
  --profile execution-profile.json \
  --output validation-report.json
```

Follow [validation rules](references/validation-rules.md). `ERROR` and
`BLOCKED` cannot be overridden. A `WARNING` requires explicit user approval.

### 7. Decide CSV delivery

Create a CSV only when all conditions are true:

- validation is `PASS`, or warnings were explicitly approved;
- every output field is approved `non_pii`;
- the result is complete and not truncated;
- row count is within `max_export_rows`;
- estimated CSV size is within `max_export_bytes`.

When a limit is exceeded, report:

> The result contains `<rows>` rows and is estimated at `<bytes>` bytes, above
> the configured CSV limit of `<row-limit>` rows or `<byte-limit>` bytes. A CSV
> file cannot be created. Narrow the date range, filters, dimensions, or grain
> and run a new approved query plan.

Do not create a partial file. See
[export guidance](references/export-guidance.md).

### 8. Deliver in chat or by CSV

For a user-approved `chat` delivery, return only a small, complete, validated population-level
aggregate or scalar. Include source, partitions, grain, timezone, validation status, query hash,
and limitations. Never return raw source rows or a partial aggregate. If the result exceeds the
approved chat-row limit, require a newly confirmed CSV delivery plan.

For CSV delivery, continue only after a valid CSV exists and run:

```bash
python3 scripts/build_delivery_manifest.py \
  validation-report.json delivery-input.json \
  --output delivery-manifest.json
```

Return:

- business question and decision supported;
- source, partitions, grain, and timezone;
- result row and column counts;
- validation status and warnings;
- delivery mode and CSV path or download method when a file exists;
- limitations and unresolved questions.

Do not include credentials, row samples, private connector configuration, or
PII in the response or manifest.

### 9. Close the session

Report whether the kernel or compute application remains active. Stop
task-created compute when the execution profile requires cleanup. Do not stop a
shared user session unless the user explicitly authorises it.

## Failure handling

Use [error recovery](references/error-recovery.md). Distinguish missing
capability, authentication, authorisation, source absence, timeout, resource
limits, validation failure, PII block, and CSV limit block. Never invent a
number when a query did not complete.

## Evaluation

Before release, run the deterministic tests and the forward-test scenarios in
[evaluation](references/evaluation.md). Mark the skill `validated` only after
the portable workflow passes on two compatible agents and one approved
read-only live profile.
