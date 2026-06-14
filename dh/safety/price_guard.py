"""价格/库存数值校验 —— 红线①:价格不乱报 + 红线④:可溯源。

原理:抽取文案里出现的所有价格/数量数字,逐一比对真实事实源(RAG facts)。
文案里出现了事实源中不存在的价格 → 判定为编造 → 拦截。
这是电商第一红线,配 golden test 锁死。
"""
from __future__ import annotations

import re

# 匹配价格:￥59 / 59元 / 59块 / 59.9
_PRICE_RE = re.compile(r"(?:￥|¥)?\s*(\d+(?:\.\d+)?)\s*(?:元|块|块钱)?")
_PRICE_CONTEXT = re.compile(r"(?:￥|¥)\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:元|块钱|块)")


class PriceFabrication(Exception):
    def __init__(self, claimed: str, allowed: set[str]):
        self.claimed = claimed
        self.allowed = allowed
        super().__init__(
            f"价格编造:文案出现价格「{claimed}」,不在真实事实源 {sorted(allowed)} 内"
        )


def _norm_num(s: str) -> str:
    """归一化数字字符串:'59.0'->'59','59.90'->'59.9'。"""
    f = float(s)
    return str(int(f)) if f == int(f) else str(f)


def _extract_allowed_prices(facts: dict[str, str]) -> set[str]:
    allowed: set[str] = set()
    for key, val in facts.items():
        if "price" in key.lower() or "价" in key:
            for m in _PRICE_RE.finditer(str(val)):
                allowed.add(_norm_num(m.group(1)))
    return allowed


def assert_price_grounded(text: str, facts: dict[str, str]) -> None:
    """文案里每个带价格语境的数字都必须能在 facts 的价格字段里找到。"""
    allowed = _extract_allowed_prices(facts)
    for ctx in _PRICE_CONTEXT.finditer(text):
        m = _PRICE_RE.search(ctx.group(0))
        if not m:
            continue
        num = _norm_num(m.group(1))
        if num not in allowed:
            raise PriceFabrication(ctx.group(0).strip(), allowed)
