# Workflow contract

## Required sequence

1. Validate the version-2 business request.
2. Validate the domain-neutral `data-processing-helper` reasoning contract.
3. Obtain catalog-backed source pins through `datahub-explorer`.
4. Show and approve the complete version-2 query preview.
5. Validate the version-3 explorer handoff.
6. Obtain an authorisation receipt when the query contains PII/sensitive fields, samples rows, or
   materialises data locally.
7. Execute the approved preview through the plugin's `jupyter` MCP.
8. Validate completeness, calculations, limits, and authorisation.
9. Ask `data-processing-helper` to interpret the validated result.
10. Deliver according to the explicit output request.

## Authorisation receipt

The receipt is execution evidence, not a credential. It must include:

- receipt ID, authenticated principal, profile, and evidence source;
- query hash;
- allowed purpose, fields, classifications, and actions;
- issued and expiry timestamps.

Never place token values in the receipt.

## Sampling

Use `bounded_sample` only when row inspection is needed to validate semantics or processing logic.
Limit to 100 rows, keep it local-only, and bind the reason, fields, partitions, filters, and limit
to the approved hash. A sample cannot prove result completeness or replace an aggregate.

## Approval invalidation

Re-approve after any change to source, snapshot, field, partition, filter, join, operation,
aggregation, sampling, output fields, delivery mode, or limit.

## Failure behavior

Return no business number after failed, incomplete, unapproved, unauthorised, or hash-mismatched
execution. Report the failed layer and the exact next human action.
