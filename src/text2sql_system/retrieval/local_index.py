from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TOKEN_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d{4}|\d+|[\u4e00-\u9fff]{1,4}")
CHINESE_PATTERN = re.compile(r"[\u4e00-\u9fff]+")

DOMAIN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "gmv": ("gmv", "成交额", "销售额", "支付金额", "交易额", "总销售额"),
    "订单数": ("订单数", "下单量", "成交单数", "支付订单数"),
    "购买件数": ("购买件数", "销量", "商品销量", "销售件数"),
    "城市": ("城市", "北京", "上海", "广州", "深圳", "city"),
    "渠道": ("渠道", "抖音", "小红书", "自然流量", "搜索广告", "channel"),
    "品类": ("品类", "手机", "家电", "美妆", "服饰", "category"),
    "趋势": ("趋势", "每月", "月度", "变化", "走势", "monthly"),
    "明细": ("明细", "最近", "记录", "列表", "订单记录"),
    "占比": ("占比", "比例", "退款率", "rate", "ratio"),
}

QUESTION_TYPE_HINTS: dict[str, tuple[str, ...]] = {
    "metric_total": ("多少", "总", "汇总", "是多少"),
    "time_trend": ("趋势", "每月", "月度", "走势", "变化"),
    "group_by_dimension": ("各", "按", "分布", "分组"),
    "top_k": ("最高", "前", "top", "排名"),
    "detail_query": ("明细", "最近", "记录", "列出"),
    "conditional_filter": ("北京", "上海", "抖音", "小红书", "手机", "家电"),
    "conditional_aggregation": ("分别", "统计", "订单数", "有多少"),
    "ratio_analysis": ("占比", "比例", "退款率"),
}


@dataclass(frozen=True)
class SearchResult:
    case: dict[str, Any]
    score: float
    bm25_score: float
    metadata_score: float
    matched_terms: tuple[str, ...]


class LocalCaseIndex:
    def __init__(self, cases: list[dict[str, Any]]) -> None:
        self.cases = cases
        self.documents = [case_to_document(case) for case in cases]
        self.doc_tokens = [tokenize(document) for document in self.documents]
        self.doc_lengths = [len(tokens) for tokens in self.doc_tokens]
        self.avg_doc_length = sum(self.doc_lengths) / len(self.doc_lengths) if self.doc_lengths else 0.0
        self.document_frequency = self._document_frequency()

    @classmethod
    def from_jsonl(cls, path: str | Path) -> "LocalCaseIndex":
        cases: list[dict[str, Any]] = []
        with Path(path).open("r", encoding="utf-8") as file:
            for line in file:
                stripped = line.strip()
                if stripped:
                    cases.append(json.loads(stripped))
        return cls(cases)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        query_tokens = expand_query_tokens(tokenize(query))
        results: list[SearchResult] = []
        for case, tokens in zip(self.cases, self.doc_tokens):
            bm25_score = self._bm25(query_tokens, tokens)
            metadata_score = self._metadata_score(query, query_tokens, case)
            score = bm25_score + metadata_score
            if score <= 0:
                continue
            matched_terms = tuple(sorted(set(query_tokens) & set(tokens)))
            results.append(
                SearchResult(
                    case=case,
                    score=round(score, 4),
                    bm25_score=round(bm25_score, 4),
                    metadata_score=round(metadata_score, 4),
                    matched_terms=matched_terms,
                )
            )
        return sorted(results, key=lambda item: item.score, reverse=True)[:top_k]

    def _document_frequency(self) -> Counter[str]:
        frequency: Counter[str] = Counter()
        for tokens in self.doc_tokens:
            frequency.update(set(tokens))
        return frequency

    def _bm25(self, query_tokens: list[str], doc_tokens: list[str]) -> float:
        if not query_tokens or not doc_tokens:
            return 0.0
        k1 = 1.5
        b = 0.75
        total_docs = len(self.doc_tokens)
        doc_counter = Counter(doc_tokens)
        score = 0.0
        for token in query_tokens:
            term_frequency = doc_counter[token]
            if term_frequency == 0:
                continue
            doc_frequency = self.document_frequency[token]
            idf = math.log(1 + (total_docs - doc_frequency + 0.5) / (doc_frequency + 0.5))
            denominator = term_frequency + k1 * (1 - b + b * len(doc_tokens) / max(self.avg_doc_length, 1))
            score += idf * (term_frequency * (k1 + 1) / denominator)
        return score

    def _metadata_score(self, query: str, query_tokens: list[str], case: dict[str, Any]) -> float:
        score = 0.0
        lowered_query = query.lower()
        metadata_values = [
            *case.get("metrics", []),
            *case.get("tables", []),
            *case.get("columns", []),
            *case.get("dimensions", []),
            case.get("question_type", ""),
            case.get("difficulty", ""),
        ]
        for value in metadata_values:
            if value and str(value).lower() in lowered_query:
                score += 1.0

        for question_type, hints in QUESTION_TYPE_HINTS.items():
            if case.get("question_type") == question_type and any(hint.lower() in lowered_query for hint in hints):
                score += 1.5

        metric_tokens = {token.lower() for metric in case.get("metrics", []) for token in tokenize(str(metric))}
        if metric_tokens & set(query_tokens):
            score += 1.0
        return score


def case_to_document(case: dict[str, Any]) -> str:
    parts = [
        case.get("question", ""),
        case.get("question_type", ""),
        case.get("difficulty", ""),
        " ".join(case.get("metrics", [])),
        " ".join(case.get("tables", [])),
        " ".join(case.get("columns", [])),
        " ".join(case.get("dimensions", [])),
        " ".join(case.get("filters", [])),
        " ".join(case.get("sql_ops", [])),
    ]
    return " ".join(str(part) for part in parts if part)


def tokenize(text: str) -> list[str]:
    tokens = [token.lower() for token in TOKEN_PATTERN.findall(text)]
    for chinese_text in CHINESE_PATTERN.findall(text):
        tokens.extend(chinese_ngrams(chinese_text))
    return tokens


def chinese_ngrams(text: str) -> list[str]:
    grams: list[str] = []
    for size in (1, 2, 3, 4):
        if len(text) < size:
            continue
        grams.extend(text[index : index + size] for index in range(len(text) - size + 1))
    return grams


def expand_query_tokens(tokens: list[str]) -> list[str]:
    expanded = list(tokens)
    token_set = set(tokens)
    for canonical, synonyms in DOMAIN_SYNONYMS.items():
        lowered_synonyms = {synonym.lower() for synonym in synonyms}
        if token_set & lowered_synonyms:
            expanded.append(canonical.lower())
            expanded.extend(lowered_synonyms)
    return expanded
