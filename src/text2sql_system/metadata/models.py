from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    semantic_type: str
    comment: str = ""
    common: bool = False
    sensitive: bool = False
    sample_values: tuple[str, ...] = ()


@dataclass(frozen=True)
class Table:
    name: str
    comment: str
    primary_key: str
    columns: tuple[Column, ...]

    def get_column(self, name: str) -> Column | None:
        return next((column for column in self.columns if column.name == name), None)


@dataclass(frozen=True)
class Relationship:
    left_table: str
    left_column: str
    right_table: str
    right_column: str
    type: str = "many_to_one"

    @property
    def tables(self) -> frozenset[str]:
        return frozenset((self.left_table, self.right_table))

    def join_condition(self, from_table: str, to_table: str) -> str:
        if from_table == self.left_table and to_table == self.right_table:
            return f"{self.left_table}.{self.left_column} = {self.right_table}.{self.right_column}"
        if from_table == self.right_table and to_table == self.left_table:
            return f"{self.left_table}.{self.left_column} = {self.right_table}.{self.right_column}"
        raise ValueError(f"Relationship does not connect {from_table} and {to_table}")


@dataclass(frozen=True)
class Schema:
    database: str
    dialect: str
    tables: tuple[Table, ...]
    relationships: tuple[Relationship, ...] = ()

    def get_table(self, name: str) -> Table | None:
        return next((table for table in self.tables if table.name == name), None)

    def has_column(self, qualified_name: str) -> bool:
        table_name, column_name = split_qualified_name(qualified_name)
        table = self.get_table(table_name)
        return table is not None and table.get_column(column_name) is not None

    def column(self, qualified_name: str) -> Column:
        table_name, column_name = split_qualified_name(qualified_name)
        table = self.get_table(table_name)
        if table is None:
            raise KeyError(f"Unknown table: {table_name}")
        column = table.get_column(column_name)
        if column is None:
            raise KeyError(f"Unknown column: {qualified_name}")
        return column


@dataclass(frozen=True)
class Metric:
    name: str
    aliases: tuple[str, ...]
    expression: str
    base_table: str
    required_columns: tuple[str, ...]
    default_time_column: str
    default_filters: tuple[str, ...] = ()
    groupable: bool = True
    trendable: bool = True


@dataclass(frozen=True)
class GenerationTask:
    question_type: str
    difficulty: str
    metric: Metric
    tables: tuple[str, ...]
    dimensions: tuple[str, ...] = ()
    filters: tuple[str, ...] = ()
    select_columns: tuple[str, ...] = ()
    order_column: str = ""
    numerator_expression: str = ""
    denominator_expression: str = ""
    start_date: str = "2024-01-01"
    end_date: str = "2025-01-01"
    time_grain: str = "month"
    limit: int = 10
    nl_style: str = "business_standard"
    sql_ops: tuple[str, ...] = field(default_factory=tuple)


def split_qualified_name(qualified_name: str) -> tuple[str, str]:
    parts = qualified_name.split(".")
    if len(parts) != 2:
        raise ValueError(f"Expected qualified name '<table>.<column>', got {qualified_name!r}")
    return parts[0], parts[1]
