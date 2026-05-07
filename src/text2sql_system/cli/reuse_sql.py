from __future__ import annotations

import argparse
import json

from text2sql_system.retrieval.local_index import LocalCaseIndex
from text2sql_system.sql_reuse.parameterizer import SqlParameterizer


def main() -> None:
    parser = argparse.ArgumentParser(description="Reuse the best matching NL-SQL case by replacing simple parameters.")
    parser.add_argument("query", help="Natural language query.")
    parser.add_argument("--cases", default="data/generated/nl_sql_cases.executed.jsonl", help="Cases JSONL path.")
    parser.add_argument("--top-k", type=int, default=5, help="Candidate cases to inspect.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    index = LocalCaseIndex.from_jsonl(args.cases)
    candidates = index.search(args.query, top_k=args.top_k)
    parameterizer = SqlParameterizer()

    attempts = []
    for candidate in candidates:
        result = parameterizer.reuse(args.query, candidate.case)
        attempts.append(
            {
                "case_id": candidate.case.get("id"),
                "question": candidate.case.get("question"),
                "score": candidate.score,
                "reusable": result.reusable,
                "reason": result.reason,
                "replacements": result.replacements,
                "sql": result.reused_sql,
            }
        )
        if result.reusable:
            if args.json:
                print(json.dumps({"query": args.query, "result": attempts[-1], "attempts": attempts}, ensure_ascii=False, indent=2))
            else:
                print_text_result(args.query, attempts[-1])
            return

    payload = {"query": args.query, "result": None, "attempts": attempts}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Query: {args.query}")
        print("No reusable SQL found from current candidates.")
        for attempt in attempts:
            print(f"- {attempt['case_id']} reusable={attempt['reusable']} reason={attempt['reason']}")


def print_text_result(query: str, result: dict[str, object]) -> None:
    print(f"Query: {query}")
    print(f"Source: {result['case_id']} score={result['score']}")
    print(f"Question: {result['question']}")
    print(f"Replacements: {json.dumps(result['replacements'], ensure_ascii=False)}")
    print("SQL:")
    for line in str(result["sql"]).splitlines():
        print(f"  {line}")


if __name__ == "__main__":
    main()
