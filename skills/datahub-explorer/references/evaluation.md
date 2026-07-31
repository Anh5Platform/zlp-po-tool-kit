# Evaluation

Run:

```bash
python3 -m unittest discover -s scripts/tests -p "test_*.py" -v
```

Required cases:

1. Catalog-backed aggregate preview produces a canonical hash.
2. A bounded local-only sample at or below 100 rows passes.
3. An unbounded or unjustified sample blocks.
4. PII or sensitive fields can be previewed only with `authorization_required: true`.
5. Credential keys block preview and handoff creation.
6. Human approval binds the business request and exact query hash.
7. Any preview mutation invalidates approval.
8. Catalog pins exactly match the preview sources.
9. The handoff target is `zalopay-data-analytics`.
10. `READY_WITH_GAPS` permits bounded validation only.

Forward-test source ambiguity, missing classification, aggregate preview, sample preview, PII
preview, and post-approval mutation. This skill must stop before execution.
