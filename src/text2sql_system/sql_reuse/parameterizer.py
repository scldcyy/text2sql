from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


YEAR_PATTERN = re.compile(r"(20\d{2})\s*年?|(?<!\d)(20\d{2})(?!\d)")
TOP_K_PATTERN = re.compile(r"(?:前|top\s*)(\d+)|(\d+)\s*(?:个|条|名)", re.IGNORECASE)

CITY_VALUES = ("北京", "上海", "广州", "深圳")
CHANNEL_VALUES = ("自然流量", "抖音", "小红书", "搜索广告")
CATEGORY_VALUES = ("手机", "家电", "美妆", "服饰")
STATUS_ALIASES = {
    "已支付": "PAID",
    "支付成功": "PAID",
    "已退款": "REFUNDED",
    "退款": "REFUNDED",
    "未支付": "UNPAID",
    "取消": "CANCELLED",
    "已取消": "CANCELLED",
}


@dataclass(frozen=True)
class ReuseResult:
    source_case: dict[str, Any]
    reused_sql: str
    replacements: dict[str, Any]
    reusable: bool
    reason: str = ""


class SqlParameterizer:
    def reuse(self, query: str, case: dict[str, Any]) -> ReuseResult:
        sql = str(case.get("sql", ""))
        replacements: dict[str, Any] = {}
        reused_sql = sql

        year = extract_year(query)
        if year and "2024-01-01" in reused_sql and "2025-01-01" in reused_sql:
            reused_sql = reused_sql.replace("2024-01-01", f"{year}-01-01")
            reused_sql = reused_sql.replace("2025-01-01", f"{year + 1}-01-01")
            replacements["year"] = year

        limit = extract_limit(query)
        if limit is not None:
            new_sql = re.sub(r"LIMIT\s+\d+", f"LIMIT {limit}", reused_sql, flags=re.IGNORECASE)
            if new_sql != reused_sql:
                reused_sql = new_sql
                replacements["limit"] = limit

        for column, values, key in (
            ("users.city", CITY_VALUES, "city"),
            ("users.channel", CHANNEL_VALUES, "channel"),
            ("products.category_name", CATEGORY_VALUES, "category"),
        ):
            value = extract_enum_value(query, values)
            if value:
                new_sql = replace_sql_string_filter(reused_sql, column, value)
                if new_sql != reused_sql:
                    reused_sql = new_sql
                    replacements[key] = value

        status = extract_status(query)
        if status:
            new_sql = replace_sql_string_filter(reused_sql, "orders.order_status", status)
            if new_sql != reused_sql:
                reused_sql = new_sql
                replacements["order_status"] = status

        if reused_sql == sql:
            return ReuseResult(
                source_case=case,
                reused_sql=sql,
                replacements={},
                reusable=False,
                reason="No supported reusable parameters were found in the query or source SQL.",
            )
        return ReuseResult(
            source_case=case,
            reused_sql=reused_sql,
            replacements=replacements,
            reusable=True,
        )


def extract_year(query: str) -> int | None:
    match = YEAR_PATTERN.search(query)
    if not match:
        return None
    value = match.group(1) or match.group(2)
    return int(value)


def extract_limit(query: str) -> int | None:
    match = TOP_K_PATTERN.search(query)
    if not match:
        return None
    value = match.group(1) or match.group(2)
    number = int(value)
    if 1 <= number <= 100:
        return number
    return None


def extract_enum_value(query: str, values: tuple[str, ...]) -> str | None:
    for value in values:
        if value in query:
            return value
    return None


def extract_status(query: str) -> str | None:
    for alias, status in STATUS_ALIASES.items():
        if alias in query:
            return status
    return None


def replace_sql_string_filter(sql: str, column: str, value: str) -> str:
    pattern = re.compile(rf"({re.escape(column)}\s*=\s*)'[^']+'", re.IGNORECASE)
    return pattern.sub(rf"\1'{value}'", sql)
