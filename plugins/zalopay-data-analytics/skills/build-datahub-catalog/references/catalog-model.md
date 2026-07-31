# Catalog model v2

## Storage and identity

```text
catalog-root/
  datasets/
  technical-metadata/
  schemas/
  claims/
  relationships/
  evidence/
  domains/
  drafts/
  catalog-index.yaml
```

YAML is the interchange format; JSON-compatible YAML works without optional dependencies. Every
canonical record has `catalog_version: 2`, one `kind`, a stable ID, and `review`.

- Dataset identity is the complete DataHub URN, including platform and environment.
- Paths and aliases are attributes, never identity.
- Field references use `<dataset-urn>#<field-name>`.
- Draft proposal files are safety-scanned but never indexed or searched.

## Entity contracts

### Dataset

Stable identity only:

```yaml
catalog_version: 2
kind: Dataset
dataset_id: "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.transactions,PROD)"
platform: hdfs
environment: PROD
qualified_name: example.transactions
provisional: false
evidence_ids: ["evidence:<identity-source>"]
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

A provisional Dataset uses `provisional:<local-id>` and must stay draft. Location and lifecycle do
not belong in Dataset.

### Evidence

```yaml
catalog_version: 2
kind: Evidence
evidence_id: "evidence:<derived-prefix>"
evidence_kind: datahub_metadata
source_identity: "sanitised:dataset/example-transactions"
source_revision: "metadata-v3"
observed_at: "2026-01-15T10:00:00Z"
locator: "sanitised:dataset/example-transactions"
content_hash: "sha256:<payload-hash>"
authority_scope: [canonical_identity, path, lifecycle_status]
derived_from: []
supersedes: []
captured_by: {tool: approved-metadata-connector, version: "1"}
observation_scope:
  metadata_only: true
  row_data_collected: false
  fact_fingerprints:
    canonical_identity: "sha256:<observed-value-hash>"
limitations: Metadata only.
fresh_until: "2026-04-15T10:00:00Z"
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

The validator derives `evidence_id` from `source_identity`, `source_revision`, and `content_hash`.
The same source revision is therefore idempotent. Evidence is immutable; corrections create a new
record with `supersedes`. Every authority scope also carries a value fingerprint that must equal
the canonical fingerprint of the governed subject plus the complete Dataset identity, schema,
technical fact, claim, or relationship payload. Claim hashes include subject and authority fact;
Relationship hashes include validation scope. Matching evidence IDs alone are insufficient.

Allowed authority scopes are canonical identity, path, schema, lifecycle status, business meaning,
use case, owner, documentation, value domain, and join validation.

### SchemaSnapshot

```yaml
catalog_version: 2
kind: SchemaSnapshot
snapshot_id: "<dataset-urn>@schema:v3"
dataset_id: "<dataset-urn>"
source_version: "3"
fingerprint: "sha256:<canonical-fields-hash>"
observed_at: "2026-01-15T10:00:00Z"
evidence_ids: ["evidence:<schema-source>"]
fields:
  - name: transaction_id
    native_type: string
    nullable: false
    definition: Stable fictional transaction identifier.
    default: null
    example: null
    pii: none
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

Fingerprint is SHA-256 over compact sorted-key JSON for `fields`.

### TechnicalMetadataSnapshot

```yaml
catalog_version: 2
kind: TechnicalMetadataSnapshot
technical_snapshot_id: "<dataset-urn>@technical:v3"
dataset_id: "<dataset-urn>"
source_revision: "metadata-v3"
observed_at: "2026-01-15T10:00:00Z"
lifecycle_status: Active
schema_snapshot_id: "<dataset-urn>@schema:v3"
locations:
  - uri: "hdfs://example-cluster/example/transactions"
    format: avro
    partition_spec: ["date={YYYY-MM-DD}"]
    access_profile: approved-encrypted-reader
properties: {}
evidence_ids: ["evidence:<technical-source>"]
fingerprint: "sha256:<canonical-technical-facts-hash>"
valid_from: "2026-01-15T10:00:00Z"
valid_to: null
supersedes: []
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

Fingerprint payload contains only `lifecycle_status`, `locations`, and `properties`. Lifecycle uses
`Draft`, `Active`, `Inactive`, or `Deprecated`; it is not the governance review state.

### SemanticClaim

```yaml
catalog_version: 2
kind: SemanticClaim
claim_id: claim:example-transaction-grain
subject_id: "<dataset-urn>"
predicate: has_grain
authority_fact: business_meaning
value: one row per fictional transaction
evidence_ids: ["evidence:<business-source>"]
valid_from: null
valid_to: null
conflicts_with: []
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

Do not use a record-level confidence score. Use evidence, freshness, validity, review, conflicts,
and limitations.

### Relationship

```yaml
catalog_version: 2
kind: Relationship
relationship_id: relationship:transaction-to-account-v1
left_snapshot_id: "<transaction-urn>@schema:v3"
left_field: "<transaction-urn>#account_id"
right_snapshot_id: "<account-urn>@schema:v2"
right_field: "<account-urn>#account_id"
cardinality: many_to_one
casts: []
valid_from: "2026-01-01"
valid_to: null
validation_scope: {partitions: ["date=2026-01"], checks: [join_validation]}
evidence_ids: ["evidence:<join-validation>"]
review: {status: accepted, reviewed_by: reviewer@example, reviewed_at: "2026-01-16T10:00:00Z"}
```

Allowed cardinalities are one-to-one, one-to-many, many-to-one, many-to-many, and unknown using
snake_case. Unknown blocks a `READY` handoff that needs the join.

### DomainPack

Domain packs scope aliases and semantic claims. A Dataset is canonical once but may appear in many
domains. Aliases must be unique inside a domain. Only accepted domain packs affect default search.

## Governance and evolution

Allowed transitions:

```text
draft -> reviewed -> accepted -> deprecated
draft -> rejected
reviewed -> rejected
```

AI creates only draft. Non-draft review requires reviewer identity and RFC 3339 timestamp.

- Technical metadata, schema, and evidence records are content-immutable once recorded.
- Any accepted record is content-immutable.
- Review-only transitions may preserve the same ID; factual changes require a new ID and lineage.
- Never delete accepted history; deprecate it.
- Schema additions are additive; removals and incompatible changes are breaking; possible renames
  are unknown, never inferred.

`catalog-index.yaml` is deterministic and maps Dataset IDs, technical snapshot IDs, domains, and
scoped aliases. It has no generation timestamp and must never be hand-edited.
