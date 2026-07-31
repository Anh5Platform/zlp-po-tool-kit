# Output contract

## Chat

Use by default. Return a small aggregate scalar or table with the decision takeaway, metric
definition, period, grain, source pins, query hash, validation status, interpretation, and caveats.
Never include raw PII or sensitive row values.

## CSV

Create only on explicit user request. Require:

- complete, untruncated output;
- result rows and estimated bytes within approved limits;
- exact approved columns;
- validation status `PASS` or explicitly approved warning;
- checksum and provenance;
- local-materialisation authorisation when restricted fields are present.

Do not split, truncate, sample, compress, or switch formats to evade a limit.

## HTML

Create only on explicit user request. Build from validated results, state caveats and provenance,
and keep assets self-contained where practical. Require local-materialisation authorisation when
restricted fields are present.

## Bounded samples

Samples are validation artifacts, not final analytical results. Report only whether the stated
validation objective passed unless the user has explicit authorisation to receive the local
sample artifact.
