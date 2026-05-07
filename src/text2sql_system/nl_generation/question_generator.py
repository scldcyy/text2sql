from __future__ import annotations

from text2sql_system.metadata.models import GenerationTask, split_qualified_name


class QuestionGenerator:
    def generate(self, task: GenerationTask) -> tuple[str, ...]:
        metric_name = task.metric.name
        alias = task.metric.aliases[0] if task.metric.aliases else metric_name
        year = task.start_date[:4]

        if task.question_type == "time_trend":
            return (
                f"查询 {year} 年每个月的 {metric_name} 趋势。",
                f"帮我看一下 {year} 年每个月的{alias}变化。",
                f"{year} 年月度 {metric_name} 是多少？",
                f"Show monthly {metric_name} in {year}.",
            )
        if task.question_type in {"group_by_dimension", "top_k"} and task.dimensions:
            dimension_label = self._dimension_label(task.dimensions[0])
            if task.question_type == "top_k":
                return (
                    f"查询 {year} 年 {metric_name} 最高的前 {task.limit} 个{dimension_label}。",
                    f"{year} 年哪些{dimension_label}贡献的{alias}最高？",
                    f"按{dimension_label}看 {year} 年 {metric_name} Top {task.limit}。",
                )
            return (
                f"统计 {year} 年各{dimension_label}的 {metric_name}。",
                f"按{dimension_label}汇总 {year} 年{alias}。",
                f"{year} 年不同{dimension_label}的 {metric_name} 分布。",
            )
        if task.question_type == "detail_query":
            return (
                f"查询 {year} 年最近 {task.limit} 条订单明细。",
                f"列出 {year} 年最新的 {task.limit} 笔订单。",
                f"看一下 {year} 年最近订单记录。",
            )
        if task.question_type == "conditional_filter":
            filter_label = self._filter_label(task.filters[0] if task.filters else "")
            return (
                f"查询 {year} 年{filter_label}的最近 {task.limit} 条订单。",
                f"列出 {year} 年{filter_label}订单明细。",
                f"帮我看一下 {year} 年{filter_label}的订单记录。",
            )
        if task.question_type == "conditional_aggregation" and task.dimensions:
            dimension_label = self._dimension_label(task.dimensions[0])
            filter_label = self._filter_label(task.filters[-1] if task.filters else "")
            return (
                f"按{dimension_label}统计 {year} 年{filter_label}订单数。",
                f"{year} 年各{dimension_label}{filter_label}订单有多少？",
                f"统计不同{dimension_label}里{filter_label}订单的数量。",
            )
        if task.question_type == "ratio_analysis" and task.dimensions:
            dimension_label = self._dimension_label(task.dimensions[0])
            return (
                f"分析 {year} 年各{dimension_label}的退款订单占比。",
                f"{year} 年不同{dimension_label}退款率是多少？",
                f"按{dimension_label}看退款订单比例。",
            )
        return (
            f"查询 {year} 年的 {metric_name}。",
            f"{year} 年{alias}是多少？",
            f"统计 {year} 年 {metric_name}。",
        )

    def _dimension_label(self, qualified_column: str) -> str:
        _, column_name = split_qualified_name(qualified_column)
        labels = {
            "city": "城市",
            "channel": "渠道",
            "category_name": "品类",
            "order_status": "订单状态",
        }
        return labels.get(column_name, column_name)

    def _filter_label(self, filter_expression: str) -> str:
        labels = {
            "users.city = '北京'": "北京用户",
            "users.city = '上海'": "上海用户",
            "users.channel = '抖音'": "抖音渠道用户",
            "users.channel = '小红书'": "小红书渠道用户",
            "orders.order_status = 'PAID'": "已支付",
            "orders.order_status = 'REFUNDED'": "已退款",
            "products.category_name = '手机'": "手机品类",
            "products.category_name = '家电'": "家电品类",
        }
        return labels.get(filter_expression, filter_expression)
