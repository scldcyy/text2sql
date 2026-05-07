from __future__ import annotations

import argparse
from decimal import Decimal
import json
from pathlib import Path
from datetime import date, datetime, time
from typing import Any

from text2sql_system.metadata.loader import load_schema
from text2sql_system.sql_execution.mysql_executor import MySqlConfig, MySqlExecutor
from text2sql_system.sql_generation.validator import SqlValidator


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute generated NL-SQL cases against MySQL.")
    parser.add_argument("--schema", default="config/schema.json", help="Path to schema metadata JSON.")
    parser.add_argument("--input", default="data/generated/nl_sql_cases.jsonl", help="Input cases JSONL path.")
    parser.add_argument("--output", default="data/generated/nl_sql_cases.executed.jsonl", help="Output JSONL path.")
    parser.add_argument("--mysql-config", default="config/mysql.local.json", help="MySQL config JSON path.")
    parser.add_argument("--limit", type=int, default=0, help="Only execute the first N cases. 0 means all cases.")
    parser.add_argument("--preview-rows", type=int, default=5, help="Rows to store as execution preview per case.")
    args = parser.parse_args()

    schema = load_schema(args.schema)
    executor = MySqlExecutor(
        config=MySqlConfig.from_file_or_env(args.mysql_config),
        validator=SqlValidator(schema),
        preview_rows=args.preview_rows,
    )

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    success = 0
    with input_path.open("r", encoding="utf-8") as source, output_path.open("w", encoding="utf-8") as target:
        for line in source:
            if args.limit and total >= args.limit:
                break
            case = json.loads(line)
            result = executor.execute(case["sql"])
            case["execution_success"] = result.success
            case["avg_latency_ms"] = result.latency_ms
            case["result_row_count"] = result.row_count
            case["result_preview"] = to_jsonable(list(result.rows))
            case["execution_error"] = result.error
            target.write(json.dumps(case, ensure_ascii=False) + "\n")
            total += 1
            if result.success:
                success += 1

    print(f"Executed {total} cases, {success} succeeded, {total - success} failed -> {output_path}")


if __name__ == "__main__":
    main()
