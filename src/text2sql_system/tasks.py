from __future__ import annotations

from text2sql_system.metadata.models import GenerationTask, Metric
from text2sql_system.sql_generation.templates import TEMPLATES


def default_tasks(metrics: tuple[Metric, ...]) -> tuple[GenerationTask, ...]:
    tasks: list[GenerationTask] = []
    metric_by_name = {metric.name: metric for metric in metrics}

    for metric in metrics:
        tasks.append(
            GenerationTask(
                question_type="metric_total",
                difficulty=TEMPLATES["metric_total"].difficulty,
                metric=metric,
                tables=(metric.base_table,),
                sql_ops=TEMPLATES["metric_total"].sql_ops,
            )
        )
        if metric.trendable:
            tasks.append(
                GenerationTask(
                    question_type="time_trend",
                    difficulty=TEMPLATES["time_trend"].difficulty,
                    metric=metric,
                    tables=(metric.base_table,),
                    sql_ops=TEMPLATES["time_trend"].sql_ops,
                )
            )

    gmv = metric_by_name["GMV"]
    order_count = metric_by_name["订单数"]
    tasks.extend(
        (
            GenerationTask(
                question_type="group_by_dimension",
                difficulty=TEMPLATES["group_by_dimension"].difficulty,
                metric=gmv,
                tables=("users", "orders"),
                dimensions=("users.city",),
                sql_ops=TEMPLATES["group_by_dimension"].sql_ops,
            ),
            GenerationTask(
                question_type="top_k",
                difficulty=TEMPLATES["top_k"].difficulty,
                metric=gmv,
                tables=("orders", "order_items", "products"),
                dimensions=("products.category_name",),
                limit=10,
                sql_ops=TEMPLATES["top_k"].sql_ops,
            ),
        )
    )
    tasks.extend(detail_tasks(gmv))
    tasks.extend(filter_tasks(gmv))
    tasks.extend(conditional_aggregation_tasks(order_count))
    tasks.extend(ratio_tasks(order_count))
    return tuple(tasks)


def detail_tasks(metric: Metric) -> tuple[GenerationTask, ...]:
    return (
        GenerationTask(
            question_type="detail_query",
            difficulty=TEMPLATES["detail_query"].difficulty,
            metric=metric,
            tables=("orders", "users"),
            select_columns=(
                "orders.order_id",
                "orders.pay_time",
                "orders.pay_amount",
                "orders.order_status",
                "users.city",
                "users.channel",
            ),
            order_column="orders.pay_time",
            limit=10,
            sql_ops=TEMPLATES["detail_query"].sql_ops,
        ),
        GenerationTask(
            question_type="detail_query",
            difficulty=TEMPLATES["detail_query"].difficulty,
            metric=metric,
            tables=("orders", "order_items", "products"),
            select_columns=(
                "orders.order_id",
                "orders.pay_time",
                "products.product_name",
                "products.category_name",
                "order_items.quantity",
                "orders.pay_amount",
            ),
            order_column="orders.pay_time",
            limit=10,
            sql_ops=TEMPLATES["detail_query"].sql_ops,
        ),
    )


def filter_tasks(metric: Metric) -> tuple[GenerationTask, ...]:
    specs = (
        (("users", "orders"), "users.city = '北京'"),
        (("users", "orders"), "users.city = '上海'"),
        (("users", "orders"), "users.channel = '抖音'"),
        (("users", "orders"), "users.channel = '小红书'"),
        (("orders", "order_items", "products"), "products.category_name = '手机'"),
        (("orders", "order_items", "products"), "products.category_name = '家电'"),
    )
    tasks: list[GenerationTask] = []
    for tables, filter_expression in specs:
        select_columns = (
            "orders.order_id",
            "orders.pay_time",
            "orders.pay_amount",
            "orders.order_status",
        )
        if "users" in tables:
            select_columns = (*select_columns, "users.city", "users.channel")
        if "products" in tables:
            select_columns = (*select_columns, "products.product_name", "products.category_name")
        tasks.append(
            GenerationTask(
                question_type="conditional_filter",
                difficulty=TEMPLATES["conditional_filter"].difficulty,
                metric=metric,
                tables=tables,
                filters=(filter_expression,),
                select_columns=select_columns,
                order_column="orders.pay_time",
                limit=10,
                sql_ops=TEMPLATES["conditional_filter"].sql_ops,
            )
        )
    return tuple(tasks)


def conditional_aggregation_tasks(metric: Metric) -> tuple[GenerationTask, ...]:
    specs = (
        ("users.city", ("users", "orders"), "orders.order_status = 'PAID'"),
        ("users.city", ("users", "orders"), "orders.order_status = 'REFUNDED'"),
        ("users.channel", ("users", "orders"), "orders.order_status = 'PAID'"),
        ("products.category_name", ("orders", "order_items", "products"), "orders.order_status = 'PAID'"),
        ("products.category_name", ("orders", "order_items", "products"), "orders.order_status = 'REFUNDED'"),
    )
    return tuple(
        GenerationTask(
            question_type="conditional_aggregation",
            difficulty=TEMPLATES["conditional_aggregation"].difficulty,
            metric=metric,
            tables=tables,
            dimensions=(dimension,),
            filters=(filter_expression,),
            sql_ops=TEMPLATES["conditional_aggregation"].sql_ops,
        )
        for dimension, tables, filter_expression in specs
    )


def ratio_tasks(metric: Metric) -> tuple[GenerationTask, ...]:
    return (
        GenerationTask(
            question_type="ratio_analysis",
            difficulty=TEMPLATES["ratio_analysis"].difficulty,
            metric=metric,
            tables=("users", "orders"),
            dimensions=("users.city",),
            numerator_expression="SUM(CASE WHEN orders.order_status = 'REFUNDED' THEN 1 ELSE 0 END)",
            denominator_expression="COUNT(DISTINCT orders.order_id)",
            sql_ops=TEMPLATES["ratio_analysis"].sql_ops,
        ),
        GenerationTask(
            question_type="ratio_analysis",
            difficulty=TEMPLATES["ratio_analysis"].difficulty,
            metric=metric,
            tables=("orders", "order_items", "products"),
            dimensions=("products.category_name",),
            numerator_expression="SUM(CASE WHEN orders.order_status = 'REFUNDED' THEN 1 ELSE 0 END)",
            denominator_expression="COUNT(DISTINCT orders.order_id)",
            sql_ops=TEMPLATES["ratio_analysis"].sql_ops,
        ),
    )
