---
name: datahub-explorer
description: "Find governed sources for a concrete data question, bind catalog metadata into an exact query preview, compute a canonical query hash, and stop for human approval before handing the plan to zalopay-data-analytics. Use for DataHub source selection, schema and join exploration, bounded aggregate or sample previews, and approval-bound query planning. This skill does not execute Jupyter queries or interpret results."
---

# DataHub Explorer

Turn a sourced analytical need into an exact, approval-bound query plan:

`catalog search → source selection → exact preview → query hash → human approval → orchestrator handoff`.

Use `build-datahub-catalog` for dataset identity, paths, partitions, schema snapshots, event
semantics, field classification, joins, freshness, and authority. Hand the approved preview to
`zalopay-data-analytics`. Do not call MCP/Jupyter or interpret a result.

## Required inputs

Require:

- business request hash, question, decision, purpose, grain, time range, and timezone;
- logical fields and formulas from `data-processing-helper`;
- an approved catalog root and domain pack;
- requested delivery mode; and
- whether a bounded row sample or local materialisation is required.

Keep credentials and private configuration out of previews and handoffs.

## Workflow

### 1. Search catalog before discovery

Ask `build-datahub-catalog` to rank accepted candidates and pin:

- Dataset, technical snapshot, and schema snapshot;
- path and partition style;
- required fields and classification evidence;
- event semantics and join relationships;
- encryption, freshness, authority, and known gaps.

Do not recreate domain mappings inside this skill. Stop at `NOT_READY` when source ambiguity,
classification, semantics, or join validity can change the answer.

### 2. Choose one bounded request type

- `bounded_analysis`: aggregate calculation.
- `bounded_validation`: schema-independent value-domain, null, duplicate, join-coverage, or
  cardinality validation.
- `bounded_sample`: local-only inspection of at most 100 rows for a stated validation reason.

Sampling is allowed only when it is necessary to validate semantics or processing logic. Pin the
fields, partitions, filters, reason, and row limit. Never use an implicit or unbounded sample.

### 3. Bind data handling

For every field carry catalog-backed classification evidence. Set
`data_handling.contains_restricted_data` from the selected fields.

PII or sensitive fields may remain in the preview. Mark `authorization_required: true`; the
orchestrator must obtain a runner authorization receipt before execution or local materialisation.
Never treat successful preview construction as proof of permission.

For chat delivery set `raw_values_in_chat: false`. Aggregate results remain the default delivery.

### 4. Build and show the exact preview

Create the version-2 preview spec defined in [handoff contract](references/handoff-contract.md):

```bash
python3 scripts/build_query_preview.py preview-spec.json --output query-preview.json
```

Show the user source pins, partitions, fields, classifications, filters, joins, groupings,
aggregations or sample policy, output fields, limits, delivery mode, and `query_spec_hash`.

### 5. Obtain approval

Record:

- `approved: true`;
- human reviewer identity;
- timezone-aware approval timestamp;
- approved query hash; and
- business request hash.

Changing any source, snapshot, partition, field, filter, join, operation, sample policy, output,
limit, or delivery mode creates a new hash and requires new approval.

### 6. Validate the orchestrator handoff

Create a version-3 handoff and run:

```bash
python3 scripts/validate_handoff.py handoff.json
```

The target must be `zalopay-data-analytics`. A `READY_WITH_GAPS` catalog may hand off only a
`bounded_validation` request. The handoff contains no query result or credentials.

## Output states

- `NOT_READY`: catalog evidence cannot support a deterministic source choice.
- `AWAITING_CONFIRMATION`: exact preview and hash are ready.
- `READY_FOR_EXECUTION`: approved version-3 handoff passed validation.
- `BLOCKED_APPROVAL`: approval is absent, stale, non-human, or hash-mismatched.

## Final checks

- Catalog supplied every dataset, event, field, classification, and join claim.
- Sampling, if used, is necessary, local-only, field-bounded, partition-bounded, and at most 100
  rows.
- Restricted data remains behind an explicit orchestrator authorization gate.
- The approved hash matches the complete preview.
- No Jupyter execution or business interpretation occurred in this skill.
