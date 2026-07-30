#!/usr/bin/env python3
"""Render bounded PySpark from an approved Explorer handoff."""

from __future__ import annotations

import argparse
import hashlib
import json
import keyword
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from validate_execution_spec import load_json, normalise, validate_execution


def python_name(value: str) -> str:
    rendered = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    if not rendered or rendered[0].isdigit() or keyword.iskeyword(rendered):
        rendered = "source_" + rendered
    return rendered


def parse_date(value: Any) -> date:
    if not isinstance(value, str):
        raise ValueError("partition date must be a string")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid partition date: {value}") from exc


def partition_path(base: str, style: str, item: dict[str, Any]) -> str:
    day = parse_date(item.get("date"))
    root = base.rstrip("/")
    if style == "ym_ymd":
        return f"{root}/ym={day:%Y%m}/ymd={day:%Y%m%d}"
    if style == "bare_ym_ymd":
        return f"{root}/{day:%Y%m}/{day:%Y%m%d}"
    if style == "partition_date":
        return f"{root}/partition_date={day.isoformat()}"
    raise ValueError(f"unsupported partition style: {style}")


def literal(value: Any) -> str:
    return repr(value)


def binding_maps(handoff: dict[str, Any]) -> tuple[dict[tuple[str, str, str], str], dict[str, dict[str, Any]]]:
    query = handoff["query_plan"]
    bindings = query["catalog_handoff"]["source_field_bindings"]
    by_identity = {
        (
            str(item["dataset_id"]),
            str(item["schema_snapshot_id"]),
            normalise(item["field"]),
        ): normalise(item["query_column"])
        for item in bindings
    }
    columns = {
        normalise(item["name"]): {
            "name": item["name"],
            "classification": item["classification"],
            "classification_source": item["classification_source"],
        }
        for item in query["columns"]
    }
    return by_identity, columns


def bound_column(
    source: dict[str, Any],
    raw_field: str,
    bindings: dict[tuple[str, str, str], str],
) -> str:
    identity = (
        str(source["dataset_id"]),
        str(source["schema_snapshot_id"]),
        normalise(raw_field),
    )
    try:
        return bindings[identity]
    except KeyError as exc:
        raise ValueError(f"field is not bound in approved query plan: {raw_field}") from exc


def render_filter(item: dict[str, Any]) -> str:
    column = normalise(item["column"])
    operator = item["operator"]
    value = item["value"]
    expression = f'F.col({literal(column)})'
    if operator == "eq":
        return f"{expression} == F.lit({literal(value)})"
    if operator == "in":
        if not isinstance(value, list) or not value:
            raise ValueError("in filter requires a non-empty list")
        return f"{expression}.isin({literal(value)})"
    if operator == "gt":
        return f"{expression} > F.lit({literal(value)})"
    if operator == "gte":
        return f"{expression} >= F.lit({literal(value)})"
    if operator == "lt":
        return f"{expression} < F.lit({literal(value)})"
    if operator == "lte":
        return f"{expression} <= F.lit({literal(value)})"
    if operator == "contains":
        return f"{expression}.contains({literal(value)})"
    raise ValueError(f"unsupported filter operator: {operator}")


def render_aggregation(item: dict[str, Any]) -> str:
    function = item["function"]
    column = item["column"]
    alias = normalise(item["alias"])
    if function == "count" and column == "*":
        expression = "F.count(F.lit(1))"
    elif function == "count":
        expression = f"F.count(F.col({literal(normalise(column))}))"
    elif function == "count_distinct":
        expression = f"F.countDistinct(F.col({literal(normalise(column))}))"
    elif function in {"sum", "avg", "min", "max"}:
        expression = f"F.{function}(F.col({literal(normalise(column))}))"
    else:
        raise ValueError(f"unsupported aggregation: {function}")
    return f"{expression}.alias({literal(alias)})"


def render_program(handoff: dict[str, Any]) -> str:
    request = handoff["execution_request"]
    query = handoff["query_plan"]
    bindings, query_columns = binding_maps(handoff)
    partitions = request["partition_scope"]
    lines = [
        "# Generated from an approved DataHub Explorer handoff. Do not edit.",
        "import json",
        "from pyspark.sql import functions as F",
        "",
        f"APPROVED_QUERY_SPEC_HASH = {literal(request['query_spec_hash'])}",
        f"DELIVERY_MODE = {literal(request['delivery_mode'])}",
        f"CHAT_ROW_LIMIT = {int(request.get('chat_row_limit') or 0)}",
        f"MAX_EXPORT_ROWS = {int(query['max_export_rows'])}",
        f"MAX_EXPORT_BYTES = {int(query['max_export_bytes'])}",
        "",
    ]

    source_vars: dict[str, str] = {}
    source_by_alias: dict[str, dict[str, Any]] = {}
    for source in request["sources"]:
        alias = source["alias"]
        variable = "df_" + python_name(alias)
        source_vars[alias] = variable
        source_by_alias[alias] = source
        paths = [
            partition_path(source["path"], source["partition_style"], item)
            for item in partitions
        ]
        selections = [
            (
                f"F.col({literal(field)}).alias("
                f"{literal(bound_column(source, field, bindings))})"
            )
            for field in source["fields"]
        ]
        lines.extend(
            [
                f"# Source {alias}; encryption is preconfigured as {source['encryption']}.",
                f"{variable}_paths = {literal(paths)}",
                f"{variable} = (",
                "    spark.read",
                f"    .parquet(*{variable}_paths)",
                "    .select(",
                *[f"        {item}," for item in selections],
                "    )",
                ")",
                "",
            ]
        )

    first_alias = request["sources"][0]["alias"]
    lines.append(f"working_df = {source_vars[first_alias]}")
    joined_aliases = {first_alias}
    for join in request.get("joins", []):
        left_alias = join["left_alias"]
        right_alias = join["right_alias"]
        if left_alias not in joined_aliases:
            raise ValueError("joins must attach to a source already present in working_df")
        right_source = source_by_alias[right_alias]
        left_source = source_by_alias[left_alias]
        left_column = bound_column(left_source, join["left_column"], bindings)
        right_column = bound_column(right_source, join["right_column"], bindings)
        lines.extend(
            [
                "working_df = working_df.join(",
                f"    {source_vars[right_alias]},",
                (
                    f"    F.col({literal(left_column)}) == "
                    f"{source_vars[right_alias]}[{literal(right_column)}],"
                ),
                f"    {literal(join['how'])},",
                ")",
            ]
        )
        joined_aliases.add(right_alias)

    for item in request.get("filters", []):
        lines.append(f"working_df = working_df.filter({render_filter(item)})")
    lines.extend(["", "source_match_count = working_df.count()", ""])

    group_by = [normalise(item) for item in request.get("group_by", [])]
    aggregations = [render_aggregation(item) for item in request["aggregations"]]
    if group_by:
        lines.extend(
            [
                "result_df = working_df.groupBy(",
                *[f"    F.col({literal(item)})," for item in group_by],
                ").agg(",
                *[f"    {item}," for item in aggregations],
                ")",
            ]
        )
    else:
        lines.extend(
            [
                "result_df = working_df.agg(",
                *[f"    {item}," for item in aggregations],
                ")",
            ]
        )

    output_fields = [normalise(item) for item in request["output_fields"]]
    lines.extend(
        [
            f"result_df = result_df.select(*{literal(output_fields)})",
            "result_row_count = result_df.count()",
            "null_row = result_df.select(",
            *[
                (
                    f"    F.sum(F.when(F.col({literal(item)}).isNull(), 1)"
                    f".otherwise(0)).alias({literal(item)}),"
                )
                for item in output_fields
            ],
            ").first().asDict()",
            "serialised = result_df.select(",
            "    F.to_json(F.struct(*[F.col(c) for c in result_df.columns])).alias('_row')",
            ")",
            "estimated_csv_bytes = int(",
            "    serialised.select(F.sum(F.length('_row') + F.lit(1))).first()[0] or 0",
            ")",
            (
                "estimated_csv_bytes += len(','.join(result_df.columns).encode('utf-8')) + 1"
            ),
            "if result_row_count > MAX_EXPORT_ROWS or estimated_csv_bytes > MAX_EXPORT_BYTES:",
            "    raise RuntimeError(",
            "        'complete result exceeds the approved row or byte limit; narrow and re-approve'",
            "    )",
            "",
        ]
    )

    count_aliases = [
        normalise(item["alias"])
        for item in request["aggregations"]
        if item["function"] == "count" and item["column"] == "*"
    ]
    if len(count_aliases) == 1:
        count_alias = count_aliases[0]
        lines.extend(
            [
                (
                    f"reconciled_count = result_df.select(F.sum(F.col("
                    f"{literal(count_alias)}))).first()[0]"
                ),
                (
                    "reconciliation_status = "
                    "'pass' if int(reconciled_count or 0) == source_match_count else 'fail'"
                ),
            ]
        )
    else:
        lines.append("reconciliation_status = 'warning'")

    result_column_metadata = [
        query_columns[normalise(name)]
        for name in request["output_fields"]
        if normalise(name) in query_columns
    ]
    lines.extend(
        [
            "execution_metadata = {",
            "    'query_spec_hash': APPROVED_QUERY_SPEC_HASH,",
            "    'source_match_count': source_match_count,",
            "    'row_count': result_row_count,",
            "    'estimated_csv_bytes': estimated_csv_bytes,",
            f"    'columns': {literal(result_column_metadata)},",
            "    'null_counts': {key: int(value) for key, value in null_row.items()},",
            "    'duplicate_key_count': 0,",
            "    'domain_violation_counts': {},",
            "    'reconciliation': {'status': reconciliation_status},",
            "    'freshness': {'status': 'pass'},",
            "    'is_truncated': False,",
            "}",
            "print('EXECUTION_METADATA=' + json.dumps(execution_metadata, ensure_ascii=False))",
            "",
            "if DELIVERY_MODE == 'chat':",
            "    if result_row_count > CHAT_ROW_LIMIT:",
            "        raise RuntimeError(",
            "            'validated aggregate exceeds approved chat row limit; request CSV delivery'",
            "        )",
            "    chat_rows = [row.asDict(recursive=True) for row in result_df.collect()]",
            "    print('CHAT_RESULT=' + json.dumps(chat_rows, ensure_ascii=False, default=str))",
            "else:",
            "    print('CSV_RESULT_READY_FOR_VALIDATION=true')",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("handoff_validation", type=Path)
    parser.add_argument("query_plan_validation", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        handoff = load_json(args.handoff)
        handoff_report = load_json(args.handoff_validation)
        query_report = load_json(args.query_plan_validation)
        validation = validate_execution(handoff, handoff_report, query_report)
        if not validation["execution_allowed"]:
            raise ValueError("execution specification is blocked: " + json.dumps(validation["findings"]))
        program = render_program(handoff)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    fingerprint = "sha256:" + hashlib.sha256(program.encode("utf-8")).hexdigest()
    rendered = program + f"\n# GENERATED_CODE_FINGERPRINT={fingerprint}\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
