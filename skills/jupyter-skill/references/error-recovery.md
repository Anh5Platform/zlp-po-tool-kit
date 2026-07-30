# Error Recovery

Classify the failure before retrying.

| Status | Meaning | Response |
| --- | --- | --- |
| `BLOCKED_CAPABILITY` | Required kernel, source, state inspection, or delivery capability is unavailable | Name the missing capability; do not improvise an unsafe replacement |
| `BLOCKED_PII` | A requested or discovered field is PII, suspicious, or unclassified | Stop before query or collection |
| `BLOCKED_AUTHENTICATION` | Credential is missing or expired | Ask the user to refresh it through the approved local mechanism; never request its value |
| `BLOCKED_AUTHORISATION` | The identity lacks source or field access | Report the denied scope; do not bypass it |
| `BLOCKED_CSV_LIMIT` | Result exceeds CSV row or byte limits | Do not create a file; propose a narrower new query |
| `SOURCE_NOT_FOUND` | Source or partition is absent | Recheck the approved source and date range |
| `TIMEOUT_STATE_UNKNOWN` | A submission timed out and kernel state is unknown | Inspect state before retrying |
| `RESOURCE_LIMIT` | Memory, compute, or query budget was exceeded | Reduce scan, columns, joins, or grain through a new plan |
| `VALIDATION_ERROR` | Result is incomplete or incorrect | Do not export |

## Retry rules

- Retry only transient operations whose state is known.
- Do not recreate a kernel or compute application after a timeout until state
  inspection proves the earlier attempt failed.
- Do not retry authentication or authorisation failures with the same inputs.
- Do not relax PII or CSV limits as a retry.
- Do not move a PII filter upstream, hash an identifier, or pre-aggregate an
  individual's data as a workaround.
- Do not replace a failed real query with an estimate.

## Evidence

Record the stage, classification, non-secret error summary, retry decision, and
remaining user action. Never record credential values or raw data rows.
