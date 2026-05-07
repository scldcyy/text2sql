from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from text2sql_system.metadata.models import GenerationTask
from text2sql_system.nl_generation.question_generator import QuestionGenerator
from text2sql_system.sql_generation.generator import SqlGenerator
from text2sql_system.sql_generation.validator import SqlValidator


@dataclass(frozen=True)
class CaseBuildResult:
    cases: tuple[dict[str, object], ...]
    rejected: tuple[dict[str, object], ...]


class CaseBuilder:
    def __init__(
        self,
        sql_generator: SqlGenerator,
        sql_validator: SqlValidator,
        question_generator: QuestionGenerator,
    ) -> None:
        self.sql_generator = sql_generator
        self.sql_validator = sql_validator
        self.question_generator = question_generator

    def build(self, tasks: tuple[GenerationTask, ...]) -> CaseBuildResult:
        cases: list[dict[str, object]] = []
        rejected: list[dict[str, object]] = []
        counter = 1
        for task in tasks:
            sql = self.sql_generator.generate(task)
            validation = self.sql_validator.validate(sql)
            if not validation.valid:
                rejected.append({"task": task.question_type, "errors": validation.errors, "sql": sql})
                continue
            for question in self.question_generator.generate(task):
                case_id = f"case_{counter:06d}"
                cases.append(self._case(case_id, question, sql, task))
                counter += 1
        return CaseBuildResult(cases=tuple(cases), rejected=tuple(rejected))

    def _case(self, case_id: str, question: str, sql: str, task: GenerationTask) -> dict[str, object]:
        columns = sorted(set((*task.metric.required_columns, *task.dimensions)))
        tables = sorted({column.split(".")[0] for column in columns} | set(task.tables) | {task.metric.base_table})
        filters = [
            f"{task.metric.default_time_column} >= {task.start_date}",
            f"{task.metric.default_time_column} < {task.end_date}",
            *task.metric.default_filters,
            *task.filters,
        ]
        return {
            "id": case_id,
            "question": question,
            "sql": sql,
            "database": self.sql_generator.schema.database,
            "dialect": self.sql_generator.schema.dialect,
            "tables": tables,
            "columns": columns,
            "metrics": [task.metric.name],
            "dimensions": list(task.dimensions),
            "filters": filters,
            "sql_ops": list(task.sql_ops),
            "question_type": task.question_type,
            "difficulty": task.difficulty,
            "nl_style": task.nl_style,
            "validated": True,
            "execution_success": None,
            "ast_hash": self._stable_hash(sql),
        }

    def _stable_hash(self, sql: str) -> str:
        normalized = " ".join(sql.lower().split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def write_jsonl(path: str | Path, rows: tuple[dict[str, object], ...]) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
