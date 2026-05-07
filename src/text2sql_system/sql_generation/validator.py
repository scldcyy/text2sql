from __future__ import annotations

import re
from dataclasses import dataclass

from text2sql_system.metadata.models import Schema
from text2sql_system.metadata.schema_graph import SchemaGraph


FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|MERGE|GRANT|REVOKE|COPY|CALL)\b",
    re.IGNORECASE,
)
QUALIFIED_COLUMN = re.compile(r"\b([a-zA-Z_][\w]*)\.([a-zA-Z_][\w]*)\b")
TABLE_AFTER_FROM_OR_JOIN = re.compile(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][\w]*)\b", re.IGNORECASE)
JOIN_EDGE = re.compile(
    r"JOIN\s+([a-zA-Z_][\w]*)\s+ON\s+([a-zA-Z_][\w]*)\.([a-zA-Z_][\w]*)\s*=\s*([a-zA-Z_][\w]*)\.([a-zA-Z_][\w]*)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: tuple[str, ...] = ()


class SqlValidator:
    def __init__(self, schema: Schema) -> None:
        self.schema = schema
        self.graph = SchemaGraph(schema)

    def validate(self, sql: str) -> ValidationResult:
        errors: list[str] = []
        normalized = sql.strip()
        if not normalized.upper().startswith("SELECT"):
            errors.append("Only SELECT statements are allowed")
        if FORBIDDEN_SQL.search(normalized):
            errors.append("SQL contains forbidden write or DDL operation")
        errors.extend(self._validate_tables(normalized))
        errors.extend(self._validate_columns(normalized))
        errors.extend(self._validate_join_edges(normalized))
        return ValidationResult(valid=not errors, errors=tuple(errors))

    def _validate_tables(self, sql: str) -> tuple[str, ...]:
        errors = []
        for table_name in TABLE_AFTER_FROM_OR_JOIN.findall(sql):
            if self.schema.get_table(table_name) is None:
                errors.append(f"Unknown table: {table_name}")
        return tuple(errors)

    def _validate_columns(self, sql: str) -> tuple[str, ...]:
        errors = []
        for table_name, column_name in QUALIFIED_COLUMN.findall(sql):
            if table_name.upper() == "DATE":
                continue
            if not self.schema.has_column(f"{table_name}.{column_name}"):
                errors.append(f"Unknown column: {table_name}.{column_name}")
        return tuple(errors)

    def _validate_join_edges(self, sql: str) -> tuple[str, ...]:
        errors = []
        for joined_table, left_table, _, right_table, _ in JOIN_EDGE.findall(sql):
            relationship = self.graph.relationship_between(left_table, right_table)
            if relationship is None:
                errors.append(f"Illegal join edge: {left_table} <-> {right_table}")
            if joined_table not in {left_table, right_table}:
                errors.append(f"JOIN table {joined_table} is not referenced by its ON condition")
        return tuple(errors)
