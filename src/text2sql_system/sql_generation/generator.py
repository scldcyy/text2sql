from __future__ import annotations

from text2sql_system.metadata.models import GenerationTask, Schema, split_qualified_name
from text2sql_system.metadata.schema_graph import SchemaGraph
from text2sql_system.sql_generation.templates import TEMPLATES


class SqlGenerator:
    def __init__(self, schema: Schema) -> None:
        self.schema = schema
        self.graph = SchemaGraph(schema)

    def generate(self, task: GenerationTask) -> str:
        template = TEMPLATES[task.question_type]
        tables = self._expand_tables(task)
        from_clause = self.graph.build_join_clause(tables)
        where_clause = self._where_clause(task)
        dimension = task.dimensions[0] if task.dimensions else ""
        return template.render(
            metric_expression=task.metric.expression,
            from_clause=from_clause,
            where_clause=where_clause,
            dimension=dimension,
            select_columns=self._select_columns(task),
            order_column=task.order_column or task.metric.default_time_column,
            case_condition=self._case_condition(task),
            numerator_expression=task.numerator_expression,
            denominator_expression=task.denominator_expression,
            time_column=task.metric.default_time_column,
            time_bucket_expression=self._time_bucket_expression(task.metric.default_time_column, task.time_grain),
            time_grain=task.time_grain,
            limit=task.limit,
        )

    def _expand_tables(self, task: GenerationTask) -> tuple[str, ...]:
        required_tables = [task.metric.base_table]
        for column_name in (*task.metric.required_columns, *task.dimensions):
            table_name, _ = split_qualified_name(column_name)
            if table_name not in required_tables:
                required_tables.append(table_name)
        for column_name in task.select_columns:
            table_name, _ = split_qualified_name(column_name)
            if table_name not in required_tables:
                required_tables.append(table_name)
        for table_name in task.tables:
            if table_name not in required_tables:
                required_tables.append(table_name)

        ordered = [required_tables[0]]
        for table_name in required_tables[1:]:
            path = self.graph.find_path(ordered[-1], table_name)
            if path is None:
                raise ValueError(f"No valid join path from {ordered[-1]} to {table_name}")
            for path_table in path[1:]:
                if path_table not in ordered:
                    ordered.append(path_table)
        return tuple(ordered)

    def _where_clause(self, task: GenerationTask) -> str:
        clauses = [
            f"{task.metric.default_time_column} >= DATE '{task.start_date}'",
            f"{task.metric.default_time_column} < DATE '{task.end_date}'",
            *task.metric.default_filters,
            *task.filters,
        ]
        return "\n  AND ".join(clauses)

    def _select_columns(self, task: GenerationTask) -> str:
        if task.select_columns:
            return ",\n    ".join(task.select_columns)
        columns = sorted(set(task.metric.required_columns))
        return ",\n    ".join(columns)

    def _case_condition(self, task: GenerationTask) -> str:
        if task.filters:
            return task.filters[-1]
        if task.metric.default_filters:
            return task.metric.default_filters[-1]
        raise ValueError("conditional_aggregation requires at least one filter or default filter")

    def _time_bucket_expression(self, time_column: str, time_grain: str) -> str:
        dialect = self.schema.dialect.lower()
        if dialect == "mysql":
            formats = {
                "day": "%Y-%m-%d",
                "week": "%x-%v",
                "month": "%Y-%m-01",
                "year": "%Y-01-01",
            }
            mysql_format = formats.get(time_grain)
            if mysql_format is None:
                raise ValueError(f"Unsupported MySQL time grain: {time_grain}")
            return f"DATE_FORMAT({time_column}, '{mysql_format}')"
        if dialect in {"postgres", "postgresql"}:
            return f"DATE_TRUNC('{time_grain}', {time_column})"
        raise ValueError(f"Unsupported SQL dialect: {self.schema.dialect}")
