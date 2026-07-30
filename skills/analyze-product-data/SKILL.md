---
name: analyze-product-data
description: "Turn a PO or PM product-data question into a governed decision workflow: diagnose metric movement, design a KPI framework, or create a source-backed readout. Use when the request may require clarifying business definitions, decomposing the problem, finding governed DataHub paths and schemas, previewing and approving an aggregate query, executing it through Jupyter, validating every result, and delivering a decision-ready analysis without exposing PII or credentials."
---

# Analyze Product Data

Provide one entry point from a product question to a reviewed decision artifact. Orchestrate the
specialist skills; do not duplicate or weaken their contracts.

## Required skills

Use the smallest applicable chain:

| Capability | Delegate to |
| --- | --- |
| Product reasoning, MECE decomposition, calculations, narrative | `data-processing-helper` |
| Dataset identity, path, schema, partition, joins, authority | `build-datahub-catalog` |
| Source selection, exact query preview, approval binding | `datahub-explorer` |
| PII, query-plan, result, and export gates | `jupyter-skill` |
| Approved HDFS/Spark execution through Jupyter | `jupyterhub-hdfs-pme` |

If a required skill or approved private configuration is unavailable, return
`BLOCKED_CAPABILITY`; never improvise a connector, path, schema, classification, or credential.

Read [analysis modes](references/analysis-modes.md) when choosing the route. Read
[workflow contract](references/workflow-contract.md) before any data execution. Read
[output contract](references/output-contract.md) before delivery.

## Hard rules

1. Never invent a metric definition, source, path, schema, number, target, or causal claim.
2. Keep facts, assumptions, hypotheses, open questions, query results, and recommendations
   separate.
3. Treat `jupyter-skill` as authoritative for privacy, limits, result validation, and export.
4. Do not query a PII, suspicious, or unclassified field. Do not analyse an identifiable
   individual or propose hashing, upstream filtering, or pre-aggregation as a workaround.
5. Search the approved catalog before discovering metadata. Do not use row samples for discovery.
6. Show the exact bounded query preview and obtain human confirmation before execution. Any
   source, partition, field, filter, join, grouping, aggregation, limit, or delivery change
   invalidates approval.
7. Execute only through the approved adapter. Never translate the original prose directly into
   Spark or SQL.
8. Never estimate or interpolate a number when execution fails.
9. Do not split, truncate, sample, compress, or change format to evade CSV limits.
10. Never place a credential, private configuration, raw row, or private catalog content in this
    public skill, chat response, query preview, validation report, or delivery manifest.

## Workflow

### 1. Frame the decision

Capture in one batch:

- decision, audience, and success threshold;
- business question and working hypothesis;
- metric definitions, numerator, denominator, exclusions, and guardrails;
- population, grain, time range, timezone, comparison, and required cuts;
- known sources and desired output;
- privacy constraints and open definitions.

Validate the structured request:

```bash
python3 scripts/validate_analysis_request.py analysis-request.json
```

Do not continue while a decision-changing definition is missing. When the user explicitly asks
the agent to choose a non-safety assumption, record the choice as an assumption.

### 2. Select one analysis mode

- `diagnose_metric`: explain movement by validating definitions, comparison periods, drivers,
  segments, and alternative explanations.
- `design_measurement`: define primary KPI, drivers, guardrails, targets, validation needs, and
  ownership. This route may finish without querying data. Return `READY_WITH_GAPS`, not `READY`,
  while any definition, target rationale, source, instrumentation, or owner remains unconfirmed.
- `build_readout`: turn validated actuals into a leadership-ready narrative with comparisons,
  drivers, caveats, and actions.

For mixed requests, establish the measurement contract before diagnosing or reporting.

### 3. Decompose before sourcing

Use `data-processing-helper` to create a decision-linked MECE tree. Start with the overall
population or metric, then branch into non-overlapping drivers and testable hypotheses. Remove a
branch if its result would not change the decision.

For every leaf, specify:

`hypothesis · metric · grain · comparison · cuts · evidence needed · likely source class`.

### 4. Resolve governed sources

Use `build-datahub-catalog` to search accepted records first and to pin dataset identity,
technical snapshot, schema snapshot, path, partitions, fields, relationships, classification,
freshness, and evidence. Expose ambiguity, conflicts, rejected candidates, and unsupported claims.

Use metadata discovery only when the approved catalog is insufficient. If authority, business
meaning, schema, freshness, or classification is unresolved, return `NOT_READY`.

### 5. Create and approve the exact query

Use `datahub-explorer` to build an aggregate-only preview. Present the source pins, partitions,
fields, filters, joins, groupings, calculations, output, limits, and canonical query hash.

Wait for confirmation. Record the human identity, timezone-aware timestamp, and exact approved
hash. Approval cannot override privacy, readiness, freshness, or size blocks.

### 6. Validate and execute

Use `jupyter-skill` to validate the execution profile and query plan. Use the selected execution
adapter only after all reports pass. For HDFS/PME, use `jupyterhub-hdfs-pme`.

Keep partition pruning, filtering, joining, and aggregation on the remote engine. Preserve exact
source-match count, result count, byte estimate, truncation state, query hash, code fingerprint,
and execution timestamps. Reuse a healthy kernel and report cleanup state.

### 7. Reconcile the result

Use `jupyter-skill` result validation, then apply the reasoning checks from
`data-processing-helper`:

- grain and denominator consistency;
- duplicate, null, exclusion, and join-cardinality checks;
- period and segment comparability;
- totals and percentages reconciliation;
- benchmark or independent-calculation cross-check;
- plausible business interpretation;
- correlation versus causation boundary.

Warnings require explicit approval. A failed or incomplete query yields no business number.

### 8. Deliver the decision artifact

Use [output contract](references/output-contract.md). Lead with the decision and verified
takeaway. Attach claim-level provenance and distinguish observed evidence from interpretation.

Create CSV only when `jupyter-skill` permits complete export. Create HTML, notebook, dashboard
specification, or measurement specification only when requested and when the relevant validation
and privacy gates pass.

### 9. Validate the workflow state

Maintain `analysis-state.json` and run:

```bash
python3 scripts/validate_analysis_state.py analysis-state.json
```

Embed the validated request in the state and bind it with its canonical SHA-256. For data-backed
work, include the typed aggregate-only query preview, explicit partitions and export limits, exact
accessed-field list, authority-backed classification manifest, human approval receipt, execution
evidence, validation report digest, and structured delivery provenance. A blocked state must name
the failed layer, code, reason, and next human action and must contain no business result. Run the
validator before approval, execution, validation, and delivery. Do not report `READY` unless the
current stage passes.

## Status vocabulary

- `NEEDS_CLARIFICATION`: decision-changing definitions remain open.
- `READY_FOR_SOURCING`: request is framed; governed source selection may begin.
- `NOT_READY`: catalog, schema, authority, freshness, or classification is insufficient.
- `AWAITING_CONFIRMATION`: an exact preview is ready for human approval.
- `BLOCKED_PII`: privacy or individual-scope gate failed.
- `BLOCKED_CAPABILITY`: required skill, profile, connector, or credential readiness is absent.
- `BLOCKED_CSV_LIMIT`: the complete validated result exceeds an export limit; create no file.
- `QUERY_FAILED`: approved execution did not complete; report no number.
- `READY_WITH_GAPS`: a validated safe subset answered only named claims.
- `READY`: every delivered claim passed the applicable gates.

## Release validation

Run [evaluation](references/evaluation.md) before publishing a revision. Treat deterministic,
contract, regression, confidentiality, and forward tests as required. Label the skill
`offline-validated` until one approved read-only live aggregate completes end to end. Treat the
current revision as `live-smoke-validated` for the approved, single-partition, aggregate-only chat
path. Continue to label encrypted-source, join, and file-delivery paths unverified until each has
its own approved live test.
