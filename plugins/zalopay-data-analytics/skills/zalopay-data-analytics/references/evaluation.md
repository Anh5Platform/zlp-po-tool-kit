# Evaluation

Run:

```bash
python3 -m unittest discover -s scripts/tests -p "test_*.py" -v
```

Required cases:

1. Aggregate chat is the default.
2. CSV and HTML require an explicit request.
3. Complete CSV within limits passes; partial or oversized CSV blocks.
4. A single named application surface passes.
5. A bounded sample at or below 100 rows passes with authorisation.
6. Unbounded sampling or missing sampling permission blocks.
7. PII processing passes with a query-bound authorisation receipt.
8. Missing, expired, or insufficient PII/local-materialisation authorisation blocks.
9. Raw restricted values in chat block.
10. Query changes invalidate approval and authorisation.
11. Helper contracts containing connector or dataset details block.
12. Explorer handoff targets `zalopay-data-analytics`, not a public executor skill.

After unit tests, validate all four skills and the plugin manifest, then run a secret scan. Treat
live Jupyter execution as a separate user-approved test.
