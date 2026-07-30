# Analysis modes

Choose one primary mode. For a mixed request, run `design_measurement` first so later numbers share
one approved definition.

## `diagnose_metric`

Use when a metric moved or appears abnormal.

Required reasoning:

1. Reconfirm the exact metric, grain, population, timezone, and comparison periods.
2. Check instrumentation, freshness, and denominator changes before business drivers.
3. Decompose the movement into mutually exclusive drivers where possible.
4. Quantify contribution, not only correlation.
5. Test alternative explanations and guardrails.
6. Return verified drivers, disproved hypotheses, residual uncertainty, and next checks.

## `design_measurement`

Use when a team needs a KPI framework, success criteria, dashboard contract, or monitoring plan.

Required output:

- decision and user of the metric;
- primary outcome metric;
- driver metrics and guardrails;
- numerator, denominator, grain, filters, exclusions, timezone, and cadence;
- target rationale and baseline requirement;
- source and instrumentation requirements;
- owner, review cadence, and failure modes.

Do not invent a baseline or target. A query is optional: run one only when the user needs a
validated baseline and approves the governed query. A draft with any unconfirmed definition,
target rationale, source, instrumentation requirement, owner, or cadence is
`READY_WITH_GAPS`; reserve `READY` for a fully confirmed measurement contract.

## `build_readout`

Use when validated actuals must become a leadership or operating review.

Required output:

- decision and headline;
- actual, comparison, and magnitude of change;
- verified drivers and contribution;
- caveats, gaps, and counter-evidence;
- recommended action, owner, and next validation;
- claim-level source, period, grain, query hash, and validation status.

Do not turn a plausible narrative into a causal claim without an appropriate design.

## Source

These modes adapt the public capabilities described by OpenAI Data Analytics: diagnosing metric
movement, designing decision-ready measurement, and operationalising insights into reports or
dashboards:

https://openai.com/business/plugins/data-analytics/
