# Workflow contract

## Ownership

| Layer | Authoritative component | Required artifact |
| --- | --- | --- |
| Business framing | `analyze-product-data` | analysis request |
| Reasoning and decomposition | `data-processing-helper` | analysis tree and calculation contract |
| Source truth | `build-datahub-catalog` | pinned sourcing plan |
| Preview and approval | `datahub-explorer` | query preview, hash, and handoff |
| Privacy and limits | `jupyter-skill` | profile, query, result, and delivery reports |
| Source execution | approved adapter | execution metadata and bounded result |
| Final synthesis | `analyze-product-data` | analysis state and decision artifact |

Apply the stricter rule when two components differ.

## State sequence

`framed → sourced → awaiting_confirmation → approved → executed → validated → delivered`

The no-query `design_measurement` route may use:

`framed → validated → delivered`

Any stage may transition to `blocked`. Never skip backwards silently; create a new request or
query hash when a decision-changing input changes.

## Hash binding

Embed the analysis request and recompute its canonical SHA-256; do not accept a self-asserted
request hash.

For a data-backed route, the following must share one canonical query hash:

- query preview;
- human approval;
- Explorer handoff;
- Jupyter query plan;
- generated executable code;
- execution metadata;
- result validation;
- delivery manifest.

Changing a source, partition, field, filter, join, grouping, aggregation, limit, or delivery mode
creates a new hash and requires new approval.

Human approval and warning acceptance are structured receipts containing a human principal,
timezone-aware RFC 3339 timestamp, exact approved digest, and rationale.

## Safety invariants

- Scope is `population` or `product`, never `individual`.
- Every accessed field and filter value has approved `non_pii` evidence.
- The classification manifest exactly covers every selected, filtered, joined, grouped, sorted,
  calculated, and delivered field and binds the query hash.
- Filters use an allowlisted operator and bind a classified value digest. Aggregations use only
  bounded scalar functions; raw-value collection is prohibited.
- Explicit partitions and export row/byte limits are inside the approved preview hash.
- Secret detection is clear.
- Blocking open questions equal zero before approval or execution.
- Executed output has a run ID, source pins, exact counts, result digest, timestamps, exhaustion
  evidence, and is not truncated.
- Delivery occurs only after `PASS` or explicitly approved warnings.
- Delivery binds source pins, query digest, result digest, validation-report digest, artifact
  digest, and delivery timestamp.
- A blocked state carries a failure layer, code, reason, and next human action; it carries no
  business facts, result metadata, or partial artifact.

## Failure behavior

Return the exact failed layer and next human action. Do not replace unavailable metadata with
memory, a failed query with an estimate, an oversized export with a partial file, or a missing
credential with a request to paste it into chat.
