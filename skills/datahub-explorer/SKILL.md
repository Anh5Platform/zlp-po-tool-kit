---
name: datahub-explorer
description: Orchestrate governed DataHub discovery, schema and path exploration, approval-bound query previews, and bounded non-PII analysis through jupyter-skill. Use when a PO, PM, or analyst needs to find candidate datasets, inspect schemas or joins, confirm an aggregate query before execution, run it through an approved Jupyter adapter, and return validated results in chat or CSV.
license: MIT
---

# DataHub Explorer

Turn a product data request into this controlled sequence:

`explore metadata if needed → preview the exact query → obtain human confirmation → execute → validate → return chat result or CSV`.

Use `build-datahub-catalog` for source identity, schema, path, partition, authority, and evidence.
Use `jupyter-skill` as the safety gate. Use a compatible execution adapter, such as
`jupyterhub-hdfs-pme`, only after the handoff and Jupyter plan both pass validation.

This skill contains no organisational catalog, private path, execution profile, or credential.
Never substitute bundled examples or historical metadata for the approved private catalog.

## Required inputs and skills

Require:

- the product decision, business question, metric meaning, grain, time range, timezone, expected
  output, and privacy constraints;
- `build-datahub-catalog` and `jupyter-skill`;
- an approved private catalog root and standards profile;
- a compatible execution profile; and
- an execution adapter for the selected source.

For HDFS/PME execution, require `jupyterhub-hdfs-pme`. Let that adapter guide credential onboarding
through approved local or connected surfaces. Never request a token, cookie, password, private URL,
or credential value in chat.

If catalog setup is missing, return a draft discovery plan and `NOT_READY`. If execution setup is
missing after sourcing is complete, return `BLOCKED_CAPABILITY` with the exact readiness action.

Read [handoff contract](references/handoff-contract.md) before producing a preview or executor
handoff. Run [evaluation](references/evaluation.md) before treating a revision as validated.

## Ownership

| Component | Owns | Must not do |
| --- | --- | --- |
| `datahub-explorer` | Conversation state, preview, approval binding, handoff, final status | Define business truth or query directly |
| `build-datahub-catalog` | Dataset identity, paths, snapshots, schema, authority, joins | Calculate metrics or return row data |
| `jupyter-skill` | Privacy gate, query-plan validation, result validation, delivery decision | Infer classification or weaken limits |
| Execution adapter | Convert the approved plan into source-specific read-only execution | Add fields, filters, joins, or operations |
| Human reviewer | Confirm meaning, source choice, query preview, and warnings | Override PII or hard safety blocks |

Apply the stricter policy when components differ.

## Workflow

### 1. Frame the request once

Capture the decision, business question, audience, metric definition, grain, time range, timezone,
known sources, desired delivery mode, and privacy constraints. Separate facts, assumptions,
hypotheses, and unknowns.

Ask only questions that can change source selection, query meaning, safety, or output. Preserve the
same answers through every handoff.

### 2. Explore metadata only when needed

Use `build-datahub-catalog` to:

1. validate the standards profile;
2. search accepted catalog records first;
3. rank candidates and disclose ties or rejected candidates;
4. discover missing metadata only through an approved authenticated surface;
5. pin Dataset, technical snapshot, schema snapshot, fields, relationships, paths, partitions, and
   evidence; and
6. validate the sourcing plan.

Do not query row data to resolve canonical identity, path, schema, business meaning, or metric
logic. Stop at `NOT_READY` when decision-changing ambiguity remains.

### 3. Present the sourcing decision

Show:

- selected and rejected candidate sources;
- path and partition style;
- schema fields required by the request;
- join and cast rules;
- freshness, authority, classification, and evidence gaps; and
- claims the query cannot establish.

Require the user or an authorised reviewer to resolve tied sources, stale evidence, missing
classification, or conflicting business definitions.

### 4. Build a bounded query preview

Choose one request type:

- `bounded_validation`: value-domain, join-coverage, join-cardinality, null, or duplicate checks.
- `bounded_analysis`: population-level count, sum, average, minimum, maximum, or grouped aggregate.

Keep both modes aggregate-only. Reject row samples, unrestricted exploration, individual-scoped
investigation, and any PII, suspicious, or unclassified field.

Create a preview specification containing the pinned sources and schemas, exact partitions,
selected fields, filters, joins, groupings, aggregations, output fields, delivery mode, execution
profile, and hard limits. Run:

```bash
python3 scripts/build_query_preview.py preview-spec.json --output query-preview.json
```

The script produces a canonical `query_spec_hash`. Present the preview and hash to the user. This
is a plan preview, not a row sample and not an executed query.

### 5. Obtain explicit confirmation

Ask the user to confirm the exact preview. Record:

- `approved: true`;
- human identity;
- timezone-aware timestamp; and
- the exact `approved_query_spec_hash`.

Any change to a source, partition, field, filter, join, grouping, aggregation, limit, or delivery
mode creates a new hash and requires new confirmation. Approval cannot override PII, readiness,
profile, freshness, or size blocks.

### 6. Validate the executor handoff

Build the envelope in [handoff contract](references/handoff-contract.md), then run:

```bash
python3 scripts/validate_handoff.py handoff.json
python3 ../jupyter-skill/scripts/validate_execution_profile.py execution-profile.json
python3 ../jupyter-skill/scripts/validate_query_plan.py query-plan.json \
  --profile execution-profile.json
```

All validators must return `PASS`. The handoff validator recomputes the preview hash and checks the
approval, request, query plan, source/schema pins, field bindings, operations, delivery mode, and
executor identity.

If skills are installed elsewhere, resolve them through the skill registry; do not assume relative
paths.

### 7. Execute only the approved query

Pass the validated handoff, query-plan validation report, and execution profile to the selected
adapter. The adapter must:

1. check connector and credential readiness without revealing secret values;
2. reuse a healthy kernel and inspect state after a timeout;
3. execute only fields and operations in the approved plan;
4. prune partitions before reading;
5. keep filters, joins, and aggregations on the remote engine;
6. compute exact result and source-match counts;
7. mark truncation explicitly; and
8. emit the result-summary shape required by `jupyter-skill`.

Never replace a failed query with an estimate. Never silently limit, sample, or partially export.

### 8. Validate and deliver

Run the Jupyter result validator before displaying or exporting results.

- `chat`: return only a small validated aggregate table or scalar plus source, time range, grain,
  timezone, query hash, and limitations.
- `csv`: create a complete CSV only when the validator allows it. Do not split, truncate, sample,
  compress, or change format to evade limits.

Warnings require explicit approval. `ERROR`, `BLOCKED`, and `BLOCKED_PII` cannot be overridden.
Keep raw values out of the handoff, result summary, validation report, and delivery manifest.

### 9. Return one state

- `AWAITING_CONFIRMATION`: sourcing is ready and an exact preview needs approval.
- `READY`: accepted sources and validated execution fully answered the request.
- `READY_WITH_GAPS`: a safe subset ran while named claims remain unresolved.
- `NOT_READY`: catalog, authority, schema, classification, or evidence is insufficient.
- `BLOCKED_PII`: a field, filter, join, grouping, output, or scope violates the privacy contract.
- `BLOCKED_CAPABILITY`: a profile, connector, credential readiness step, or executor is unavailable.
- `QUERY_FAILED`: authorised execution did not complete; report no number.

Include the next human decision. Never report a number unless the authorised query completed and
result validation passed.

## Final checks

- The approved catalog supplied source identity, path, schema, partitions, and authority.
- The preview hash matches the approval, handoff, query plan, and executed query.
- Every accessed field and filter value has approved `non_pii` evidence.
- The adapter executed no field or operation absent from the approved plan.
- Result completeness, reconciliation, freshness, and export limits passed.
- No credential, row sample, PII, or private connector configuration entered chat or artifacts.
