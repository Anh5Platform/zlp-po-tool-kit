# Validation Rules

## Query plan

Validate a structured plan before generating executable code.

```json
{
  "business_question": "How did approved product events change by week?",
  "decision_supported": "Decide whether deeper investigation is needed.",
  "source": "approved_product_events",
  "time_range": {"from": "2026-01-01", "to": "2026-01-31"},
  "grain": "week",
  "timezone": "UTC",
  "profile_name": "approved-remote-python",
  "analysis_scope": "population",
  "pii_policy": "deny",
  "columns": [
    {
      "name": "event_week",
      "classification": "non_pii",
      "classification_source": "approved catalogue",
      "uses": ["select", "group_by"]
    },
    {
      "name": "event_count",
      "classification": "non_pii",
      "classification_source": "derived aggregate",
      "uses": ["select"]
    }
  ],
  "filters": [],
  "joins": [],
  "expected_output_rows": 5,
  "max_export_rows": 100000,
  "max_export_bytes": 26214400,
  "output_format": "csv"
}
```

Hard-block the plan when:

- `pii_policy` is not `deny`;
- `analysis_scope` is missing or not `population`;
- the profile is missing, invalid, or its name and limits do not match the plan;
- a field is PII, sensitive, unknown, or unclassified;
- classification evidence is missing;
- a suspicious PII-like field name is presented as non-PII;
- a filter value is PII, unknown, or lacks approved classification evidence;
- a filter or join refers to a field absent from `columns`;
- expected output exceeds the configured CSV row limit;
- a required business or source field is missing.

Every field usage counts as a query: selection, filter, join, group, sort,
window, partition, calculation, or output.

Do not infer classification from names, types, hashing, pseudonymisation, or
aggregation. Do not accept an upstream person-level view or pre-aggregated
person-level result as a workaround. If the request is scoped to one
identifiable individual, block the entire plan even when the identifier would
not appear in the CSV.

## Result summary

Do not include row values. Use:

```json
{
  "row_count": 5,
  "estimated_csv_bytes": 2048,
  "columns": [
    {
      "name": "event_week",
      "classification": "non_pii",
      "classification_source": "approved catalogue"
    },
    {
      "name": "event_count",
      "classification": "non_pii",
      "classification_source": "derived aggregate"
    }
  ],
  "null_counts": {"event_week": 0},
  "duplicate_key_count": 0,
  "domain_violation_counts": {},
  "reconciliation": {"status": "pass", "delta": 0},
  "freshness": {"status": "pass"},
  "is_truncated": false
}
```

## Severity

| Severity | Meaning | Override |
| --- | --- | --- |
| `INFO` | Evidence or observation | Not needed |
| `WARNING` | Result may be usable with a stated limitation | Explicit approval |
| `ERROR` | Result is incorrect or incomplete | Never |
| `BLOCKED` | Safety, PII, capability, or delivery gate failed | Never |

Examples:

- PII or unknown classification: `BLOCKED`.
- CSV row or byte limit exceeded: `BLOCKED`; no file.
- Missing required column: `ERROR`.
- Truncated result: `ERROR`.
- Duplicate key when uniqueness is required: `ERROR`.
- Nulls in a required non-null column: `ERROR`.
- Freshness or reconciliation warning: `WARNING` only when expectations allow
  a warning; otherwise `ERROR`.

## Required validation dimensions

Validate:

- row count;
- required columns;
- non-PII classification and evidence;
- null requirements;
- grain and uniqueness;
- allowed value domains;
- reconciliation;
- freshness;
- truncation;
- CSV row and byte limits.

A basic row/column check is not enough to claim a result is validated.
