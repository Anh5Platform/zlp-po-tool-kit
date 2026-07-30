# CSV Export Guidance

CSV delivery is an output gate, not an automatic final step.

## Before creating a file

Confirm from engine-side metadata:

- exact result row count;
- estimated serialized CSV bytes;
- result is complete and not truncated;
- every output field is approved non-PII;
- validation has no `ERROR` or `BLOCKED` issue;
- warnings, if any, have explicit approval.

## Oversized output

If `row_count > max_export_rows` or
`estimated_csv_bytes > max_export_bytes`:

1. Do not create a CSV.
2. Do not split the result into multiple files.
3. Do not create a truncated or sampled file.
4. Do not silently compress or switch formats.
5. Report the observed count, estimate, configured limits, and safe ways to
   narrow the next query.

The user may request a new query with a narrower date range, stronger filters,
fewer dimensions, or coarser grain. Treat it as a new query plan and run the PII
gate again.

## File verification

After creating an allowed CSV:

- confirm one header row;
- confirm the CSV data row count equals the validated result row count;
- confirm the column list matches the validation report;
- confirm no temporary, index, or unnamed column was added;
- compute a SHA-256 checksum;
- create a delivery manifest;
- never include row samples in the manifest.

If file verification fails, delete or quarantine the invalid artifact and
report `ERROR`. Do not deliver it.
