from __future__ import annotations

import argparse

from text2sql_system.evaluation.execution_report import build_execution_report, load_cases, write_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an execution quality report from executed NL-SQL cases.")
    parser.add_argument("--input", default="data/generated/nl_sql_cases.executed.jsonl", help="Executed cases JSONL path.")
    parser.add_argument("--output", default="data/generated/execution_report.json", help="Report JSON path.")
    args = parser.parse_args()

    cases = load_cases(args.input)
    report = build_execution_report(cases)
    write_report(args.output, report)

    summary = report["summary"]
    print(
        "Execution report: "
        f"{summary['succeeded']}/{summary['total']} succeeded "
        f"({summary['success_rate']:.2%}) -> {args.output}"
    )


if __name__ == "__main__":
    main()
