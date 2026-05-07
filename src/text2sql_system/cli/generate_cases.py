from __future__ import annotations

import argparse
from pathlib import Path

from text2sql_system.dataset.case_builder import CaseBuilder, write_jsonl
from text2sql_system.metadata.loader import load_metrics, load_schema
from text2sql_system.nl_generation.question_generator import QuestionGenerator
from text2sql_system.sql_generation.generator import SqlGenerator
from text2sql_system.sql_generation.validator import SqlValidator
from text2sql_system.tasks import default_tasks


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate validated NL-SQL cases from metadata.")
    parser.add_argument("--schema", default="config/schema.json", help="Path to schema metadata JSON.")
    parser.add_argument("--metrics", default="config/metrics.json", help="Path to metric metadata JSON.")
    parser.add_argument("--output", default="data/generated/nl_sql_cases.jsonl", help="Output JSONL path.")
    args = parser.parse_args()

    schema = load_schema(Path(args.schema))
    metrics = load_metrics(Path(args.metrics))
    builder = CaseBuilder(
        sql_generator=SqlGenerator(schema),
        sql_validator=SqlValidator(schema),
        question_generator=QuestionGenerator(),
    )
    result = builder.build(default_tasks(metrics))
    write_jsonl(args.output, result.cases)

    print(f"Generated {len(result.cases)} cases -> {args.output}")
    if result.rejected:
        print(f"Rejected {len(result.rejected)} tasks during validation")


if __name__ == "__main__":
    main()
