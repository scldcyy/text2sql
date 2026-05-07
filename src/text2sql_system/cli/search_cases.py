from __future__ import annotations

import argparse
import json
from typing import Any

from text2sql_system.retrieval.local_index import LocalCaseIndex, SearchResult


def main() -> None:
    parser = argparse.ArgumentParser(description="Search local NL-SQL cases with a lightweight BM25-style retriever.")
    parser.add_argument("query", help="Natural language query to search for.")
    parser.add_argument("--cases", default="data/generated/nl_sql_cases.executed.jsonl", help="Cases JSONL path.")
    parser.add_argument("--top-k", type=int, default=5, help="Number of results to return.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--show-sql", action="store_true", help="Print SQL in text mode.")
    args = parser.parse_args()

    index = LocalCaseIndex.from_jsonl(args.cases)
    results = index.search(args.query, top_k=args.top_k)
    if args.json:
        print(json.dumps([result_to_dict(result) for result in results], ensure_ascii=False, indent=2))
        return
    print_text_results(args.query, results, show_sql=args.show_sql)


def result_to_dict(result: SearchResult) -> dict[str, Any]:
    case = result.case
    return {
        "score": result.score,
        "bm25_score": result.bm25_score,
        "metadata_score": result.metadata_score,
        "matched_terms": list(result.matched_terms),
        "id": case.get("id"),
        "question": case.get("question"),
        "question_type": case.get("question_type"),
        "difficulty": case.get("difficulty"),
        "metrics": case.get("metrics", []),
        "tables": case.get("tables", []),
        "sql": case.get("sql"),
    }


def print_text_results(query: str, results: list[SearchResult], show_sql: bool) -> None:
    print(f"Query: {query}")
    print(f"Results: {len(results)}")
    for index, result in enumerate(results, start=1):
        case = result.case
        print()
        print(f"{index}. {case.get('id')} score={result.score} bm25={result.bm25_score} metadata={result.metadata_score}")
        print(f"   question: {case.get('question')}")
        print(f"   type: {case.get('question_type')}  difficulty: {case.get('difficulty')}")
        print(f"   metrics: {', '.join(case.get('metrics', []))}")
        print(f"   tables: {', '.join(case.get('tables', []))}")
        if result.matched_terms:
            print(f"   matched: {', '.join(result.matched_terms)}")
        if show_sql:
            print("   sql:")
            for line in str(case.get("sql", "")).splitlines():
                print(f"     {line}")


if __name__ == "__main__":
    main()
