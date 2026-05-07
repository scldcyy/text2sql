from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GroupStats:
    total: int
    succeeded: int
    failed: int
    success_rate: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "success_rate": self.success_rate,
        }


def build_execution_report(cases: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(cases)
    succeeded = sum(1 for case in cases if case.get("execution_success") is True)
    failed = total - succeeded

    latencies = [
        int(case.get("avg_latency_ms", 0))
        for case in cases
        if case.get("execution_success") is True and case.get("avg_latency_ms") is not None
    ]
    row_counts = [
        int(case.get("result_row_count", 0))
        for case in cases
        if case.get("execution_success") is True and case.get("result_row_count") is not None
    ]

    return {
        "summary": {
            "total": total,
            "succeeded": succeeded,
            "failed": failed,
            "success_rate": safe_rate(succeeded, total),
            "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
            "max_latency_ms": max(latencies) if latencies else None,
            "avg_result_row_count": round(sum(row_counts) / len(row_counts), 2) if row_counts else None,
        },
        "by_question_type": group_by(cases, "question_type"),
        "by_difficulty": group_by(cases, "difficulty"),
        "by_metric": group_by_list_value(cases, "metrics"),
        "error_summary": error_summary(cases),
        "failed_cases": failed_cases(cases),
    }


def load_cases(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as file:
        for line in file:
            stripped = line.strip()
            if stripped:
                rows.append(json.loads(stripped))
    return rows


def write_report(path: str | Path, report: dict[str, Any]) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def group_by(cases: list[dict[str, Any]], field: str) -> dict[str, dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        groups[str(case.get(field) or "UNKNOWN")].append(case)
    return {key: stats_for(group).to_dict() for key, group in sorted(groups.items())}


def group_by_list_value(cases: list[dict[str, Any]], field: str) -> dict[str, dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        values = case.get(field) or ["UNKNOWN"]
        for value in values:
            groups[str(value)].append(case)
    return {key: stats_for(group).to_dict() for key, group in sorted(groups.items())}


def stats_for(cases: list[dict[str, Any]]) -> GroupStats:
    total = len(cases)
    succeeded = sum(1 for case in cases if case.get("execution_success") is True)
    failed = total - succeeded
    return GroupStats(total=total, succeeded=succeeded, failed=failed, success_rate=safe_rate(succeeded, total))


def safe_rate(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 4)


def error_summary(cases: list[dict[str, Any]]) -> dict[str, int]:
    errors = Counter()
    for case in cases:
        if case.get("execution_success") is True:
            continue
        error = case.get("execution_error") or "UNKNOWN"
        errors[normalize_error(error)] += 1
    return dict(errors.most_common())


def failed_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    failures = []
    for case in cases:
        if case.get("execution_success") is True:
            continue
        failures.append(
            {
                "id": case.get("id"),
                "question": case.get("question"),
                "question_type": case.get("question_type"),
                "difficulty": case.get("difficulty"),
                "sql": case.get("sql"),
                "execution_error": case.get("execution_error"),
            }
        )
    return failures


def normalize_error(error: str) -> str:
    if ":" in error:
        return error.split(":", 1)[0]
    if "(" in error:
        return error.split("(", 1)[0].strip()
    return error[:120]
