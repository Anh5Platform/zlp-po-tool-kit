# DataHub Explorer handoff contract

## Preview specification

Use `spec_version: 2` and include:

- `business_request_hash`, `business_question`, `decision_supported`, `purpose`;
- `request_type`: `bounded_analysis`, `bounded_validation`, or `bounded_sample`;
- `grain`, `timezone`, exact source and snapshot pins;
- fields as `{name, classification, classification_evidence}`;
- exact partitions, operations, filters, joins, groupings, aggregations, and output fields;
- `delivery_mode`: `chat`, `csv`, or `html`;
- sample policy or `null`;
- `data_handling`; and
- hard result row and byte limits.

For a sample:

```json
{
  "request_type": "bounded_sample",
  "sample": {
    "max_rows": 20,
    "reason": "Validate event semantics before aggregation.",
    "local_only": true
  }
}
```

For PII or sensitive fields:

```json
{
  "data_handling": {
    "contains_restricted_data": true,
    "authorization_required": true,
    "local_materialization_requested": true,
    "raw_values_in_chat": false
  }
}
```

The preview builder hashes the complete specification. Never include credentials or row values.
Every filter, join endpoint, grouping, aggregation input, and direct output must reference a field
declared by a pinned source with classification evidence. Derived output fields must be declared by
an aggregation in the preview.

## Handoff envelope

Use:

```json
{
  "handoff_version": 3,
  "source_skill": "build-datahub-catalog",
  "target_skill": "zalopay-data-analytics",
  "catalog_plan": {
    "decision": "READY",
    "dataset_pins": [],
    "gaps": []
  },
  "query_preview": {
    "preview_version": 2,
    "query_spec_hash": "sha256:...",
    "spec": {}
  },
  "approval": {
    "approved": true,
    "approved_by": "human-id",
    "approved_at": "2026-07-31T10:00:00+07:00",
    "approved_query_spec_hash": "sha256:...",
    "business_request_hash": "sha256:..."
  }
}
```

The explorer stops after this envelope validates. The orchestrator owns authorization, code
generation, MCP/Jupyter execution, result validation, local materialisation, and delivery.
