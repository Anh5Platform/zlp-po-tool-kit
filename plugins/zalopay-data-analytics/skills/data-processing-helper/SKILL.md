---
name: data-processing-helper
description: "Produce domain-neutral analytical reasoning contracts for product and business data questions. Use when an orchestrator needs a metric_contract, decision-linked MECE tree, formulas, validation plan, or evidence-bounded interpretation before or after a query. This skill never selects organisational datasets, calls MCP/Jupyter, executes code, or chooses a delivery format."
---

# Data Processing Helper

Act as a reasoning component. Return analytical contracts to the calling orchestrator; do not
connect to data systems or create delivery artifacts.

## Ownership boundary

Produce only:

1. `metric_contract`
2. `mece_tree`
3. `formulas`
4. `validation_plan`
5. `interpretation` after validated query results exist

Do not:

- call MCP, Jupyter, Spark, SQL, Python, a browser, or another connector;
- select a dataset, path, event, field, partition, or join;
- embed an organisational catalog or domain mapping;
- assume one or multiple application surfaces;
- request CSV, HTML, notebook, dashboard, or another output format;
- claim that a query ran or that a number is validated.

Dataset identity, event semantics, field meaning, and join paths must arrive from
`build-datahub-catalog` through `datahub-explorer`. Execution and delivery belong to
`zalopay-data-analytics`.

## Reasoning workflow

### 1. Frame the decision

Separate:

- decision and audience;
- business question and working hypotheses;
- population, grain, time range, timezone, comparison, and cuts;
- known facts, assumptions, and decision-changing unknowns.

Ask one concise batch of questions only when an unresolved item changes metric meaning, source
selection, safety, or the decision. Record a user-delegated choice as an assumption.

### 2. Produce `metric_contract`

For every metric specify:

- name and decision purpose;
- numerator and denominator;
- grain and unit;
- population and eligibility;
- time semantics and timezone;
- exclusions and deduplication;
- dimensions and comparison baseline;
- guardrails and known limitations;
- definition owner or confirmation state.

Do not invent a domain definition. Mark it `NEEDS_CONFIRMATION` when the user or authoritative
domain pack has not confirmed it.

### 3. Produce a decision-linked MECE tree

Build the smallest tree that can change the decision:

- start with the overall metric or population;
- use mutually exclusive branches that collectively cover the relevant whole;
- attach one hypothesis, metric, comparison, and evidence need to every leaf;
- remove branches whose outcome would not affect the decision;
- state residual or intentionally excluded branches.

Use source classes such as `transaction fact`, `event log`, or `entity dimension`; do not name an
organisational dataset.

### 4. Produce formulas

Represent each calculation with:

- formula identifier;
- inputs and expected types;
- exact expression;
- grain before and after aggregation;
- null, duplicate, join, and zero-denominator behavior;
- expected output columns.

Formulas may reference logical fields only. The orchestrator binds them to catalog fields after
source selection.

### 5. Produce `validation_plan`

Cover, as applicable:

- schema/type compatibility;
- partition and period completeness;
- source-match and result counts;
- grain and uniqueness;
- nulls, duplicates, exclusions, and join cardinality;
- numerator/denominator reconciliation;
- totals, percentages, and residuals;
- comparison-period equivalence;
- benchmark or independent recalculation;
- sample-row inspection when the orchestrator authorises a bounded sample;
- statistical assumptions and uncertainty;
- correlation-versus-causation boundary.

Describe the validation; do not run it.

### 6. Interpret validated results

Accept only a result package that includes validation status, metric contract hash, query hash,
source pins, grain, time range, and caveats. If validation failed or evidence is incomplete, do
not produce a business conclusion.

Separate:

- `observed`: values directly supported by the validated result;
- `interpretation`: what the observations plausibly mean;
- `alternatives`: competing explanations;
- `recommendation`: action linked to the decision;
- `caveats`: limitations and untested branches.

Never turn association into causation without an appropriate design.

## Contract shape

Return a JSON-compatible object:

```json
{
  "contract_version": 1,
  "metric_contract": [],
  "mece_tree": {},
  "formulas": [],
  "validation_plan": [],
  "interpretation": null,
  "facts": [],
  "assumptions": [],
  "open_questions": []
}
```

Run the bundled validator when persisting or handing off this contract:

```bash
python3 scripts/validate_reasoning_contract.py reasoning-contract.json
```

## Final checks

- The response contains only the five owned analytical outputs plus facts, assumptions, and open
  questions.
- No dataset, internal path, event identifier, connector, credential, execution claim, or delivery
  artifact appears.
- Every formula and interpretation is bound to a metric contract.
- Every conclusion is supported by a validated result or is explicitly labelled as a hypothesis.
