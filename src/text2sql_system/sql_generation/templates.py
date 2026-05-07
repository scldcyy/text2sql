from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SqlTemplate:
    name: str
    difficulty: str
    sql_ops: tuple[str, ...]
    template: str

    def render(self, **kwargs: object) -> str:
        return self.template.format(**kwargs).strip()


TEMPLATES: dict[str, SqlTemplate] = {
    "metric_total": SqlTemplate(
        name="metric_total",
        difficulty="L2",
        sql_ops=("SELECT", "WHERE", "AGGREGATE"),
        template="""
SELECT
    {metric_expression} AS metric_value
{from_clause}
WHERE {where_clause};
""",
    ),
    "group_by_dimension": SqlTemplate(
        name="group_by_dimension",
        difficulty="L2",
        sql_ops=("SELECT", "WHERE", "GROUP_BY", "ORDER_BY", "AGGREGATE"),
        template="""
SELECT
    {dimension} AS dimension_value,
    {metric_expression} AS metric_value
{from_clause}
WHERE {where_clause}
GROUP BY {dimension}
ORDER BY metric_value DESC;
""",
    ),
    "top_k": SqlTemplate(
        name="top_k",
        difficulty="L2",
        sql_ops=("SELECT", "WHERE", "GROUP_BY", "ORDER_BY", "LIMIT", "AGGREGATE"),
        template="""
SELECT
    {dimension} AS dimension_value,
    {metric_expression} AS metric_value
{from_clause}
WHERE {where_clause}
GROUP BY {dimension}
ORDER BY metric_value DESC
LIMIT {limit};
""",
    ),
    "time_trend": SqlTemplate(
        name="time_trend",
        difficulty="L2",
        sql_ops=("SELECT", "WHERE", "GROUP_BY", "ORDER_BY", "TIME_BUCKET", "AGGREGATE"),
        template="""
SELECT
    {time_bucket_expression} AS time_bucket,
    {metric_expression} AS metric_value
{from_clause}
WHERE {where_clause}
GROUP BY {time_bucket_expression}
ORDER BY time_bucket;
""",
    ),
    "detail_query": SqlTemplate(
        name="detail_query",
        difficulty="L1",
        sql_ops=("SELECT", "WHERE", "ORDER_BY", "LIMIT"),
        template="""
SELECT
    {select_columns}
{from_clause}
WHERE {where_clause}
ORDER BY {order_column} DESC
LIMIT {limit};
""",
    ),
    "conditional_filter": SqlTemplate(
        name="conditional_filter",
        difficulty="L1",
        sql_ops=("SELECT", "WHERE", "ORDER_BY", "LIMIT"),
        template="""
SELECT
    {select_columns}
{from_clause}
WHERE {where_clause}
ORDER BY {order_column} DESC
LIMIT {limit};
""",
    ),
    "conditional_aggregation": SqlTemplate(
        name="conditional_aggregation",
        difficulty="L3",
        sql_ops=("SELECT", "WHERE", "GROUP_BY", "CASE_WHEN", "AGGREGATE"),
        template="""
SELECT
    {dimension} AS dimension_value,
    SUM(CASE WHEN {case_condition} THEN 1 ELSE 0 END) AS matched_count,
    COUNT(*) AS total_count
{from_clause}
WHERE {where_clause}
GROUP BY {dimension}
ORDER BY matched_count DESC;
""",
    ),
    "ratio_analysis": SqlTemplate(
        name="ratio_analysis",
        difficulty="L4",
        sql_ops=("SELECT", "WHERE", "GROUP_BY", "RATIO", "AGGREGATE"),
        template="""
SELECT
    {dimension} AS dimension_value,
    {numerator_expression} AS numerator_value,
    {denominator_expression} AS denominator_value,
    ROUND({numerator_expression} / NULLIF({denominator_expression}, 0), 4) AS ratio_value
{from_clause}
WHERE {where_clause}
GROUP BY {dimension}
ORDER BY ratio_value DESC;
""",
    ),
}
