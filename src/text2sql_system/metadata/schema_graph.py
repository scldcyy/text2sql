from __future__ import annotations

from collections import deque

from text2sql_system.metadata.models import Relationship, Schema


class SchemaGraph:
    def __init__(self, schema: Schema) -> None:
        self.schema = schema

    def find_path(self, start_table: str, end_table: str) -> tuple[str, ...] | None:
        if start_table == end_table:
            return (start_table,)

        visited = {start_table}
        queue: deque[tuple[str, ...]] = deque([(start_table,)])
        while queue:
            path = queue.popleft()
            for next_table in self._neighbors(path[-1]):
                if next_table in visited:
                    continue
                next_path = (*path, next_table)
                if next_table == end_table:
                    return next_path
                visited.add(next_table)
                queue.append(next_path)
        return None

    def relationship_between(self, left_table: str, right_table: str) -> Relationship | None:
        for relationship in self.schema.relationships:
            if relationship.tables == frozenset((left_table, right_table)):
                return relationship
        return None

    def build_join_clause(self, tables: tuple[str, ...]) -> str:
        if not tables:
            raise ValueError("At least one table is required")
        if len(tables) == 1:
            return f"FROM {tables[0]}"

        clauses = [f"FROM {tables[0]}"]
        for left_table, right_table in zip(tables, tables[1:]):
            relationship = self.relationship_between(left_table, right_table)
            if relationship is None:
                raise ValueError(f"No join path edge between {left_table} and {right_table}")
            clauses.append(f"JOIN {right_table} ON {relationship.join_condition(left_table, right_table)}")
        return "\n".join(clauses)

    def _neighbors(self, table: str) -> tuple[str, ...]:
        neighbors: list[str] = []
        for relationship in self.schema.relationships:
            if relationship.left_table == table:
                neighbors.append(relationship.right_table)
            elif relationship.right_table == table:
                neighbors.append(relationship.left_table)
        return tuple(neighbors)
