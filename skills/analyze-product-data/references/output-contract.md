# Output contract

## Always include

1. **Decision:** what decision this analysis supports.
2. **Headline:** the strongest verified takeaway, or the exact blocker.
3. **Scope:** population, grain, period, timezone, comparison, and exclusions.
4. **Evidence:** validated results with source and query provenance.
5. **Interpretation:** clearly labelled reasoning, including alternative explanations.
6. **Action:** recommendation, owner or decision-maker, and next validation.
7. **Limitations:** gaps, warnings, unsupported claims, and freshness constraints.

## Claim provenance

For every number or source-backed claim, retain:

- dataset and schema snapshot identifiers;
- partitions or time range;
- metric definition and grain;
- query-spec hash;
- execution and validation status;
- artifact checksum when a file is delivered.

Do not include private paths, raw rows, credentials, or connector configuration in a public
artifact.

## Delivery modes

- `chat`: a small validated aggregate table or scalar with provenance.
- `csv`: complete validated non-PII output within configured row and byte limits.
- `html`: self-contained decision readout; include only approved aggregates.
- `notebook`: reproducible analysis using approved private execution configuration.
- `dashboard_spec`: metric, grain, dimensions, filters, freshness, ownership, and QA contract.
- `measurement_spec`: KPI, drivers, guardrails, formulas, targets, sources, and ownership.

If a requested mode is unsafe or incomplete, return the blocker and a narrower decision-preserving
alternative. Never silently change the delivery mode.

A no-query measurement route may return chat, a dashboard specification, or a measurement
specification. It cannot produce CSV, HTML data output, or a notebook without a separately
approved data-backed request.

When a complete CSV exceeds a row or byte limit, return `BLOCKED_CSV_LIMIT` and create no file.
Splitting, truncating, sampling, compressing, or changing format is not an alternative.
