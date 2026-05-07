from __future__ import annotations

import json
from pathlib import Path

from text2sql_system.metadata.models import Column, Metric, Relationship, Schema, Table


def load_schema(path: str | Path) -> Schema:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    tables = tuple(
        Table(
            name=table["name"],
            comment=table.get("comment", ""),
            primary_key=table["primary_key"],
            columns=tuple(
                Column(
                    name=column["name"],
                    type=column["type"],
                    semantic_type=column["semantic_type"],
                    comment=column.get("comment", ""),
                    common=column.get("common", False),
                    sensitive=column.get("sensitive", False),
                    sample_values=tuple(column.get("sample_values", ())),
                )
                for column in table.get("columns", ())
            ),
        )
        for table in data["tables"]
    )
    relationships = tuple(Relationship(**relationship) for relationship in data.get("relationships", ()))
    return Schema(
        database=data["database"],
        dialect=data.get("dialect", "postgres"),
        tables=tables,
        relationships=relationships,
    )


def load_metrics(path: str | Path) -> tuple[Metric, ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return tuple(
        Metric(
            name=metric["name"],
            aliases=tuple(metric.get("aliases", ())),
            expression=metric["expression"],
            base_table=metric["base_table"],
            required_columns=tuple(metric.get("required_columns", ())),
            default_time_column=metric["default_time_column"],
            default_filters=tuple(metric.get("default_filters", ())),
            groupable=metric.get("groupable", True),
            trendable=metric.get("trendable", True),
        )
        for metric in data["metrics"]
    )
