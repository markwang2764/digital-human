"""安全兜底层统一入口 —— 4 条红线一个门。

流水线只调 SafetyGate,不直接碰单条红线。
- check_output: 话术/脚本产出后必过(红线①②④)
- check_danmaku_input: 弹幕进来必过(红线③)

任何一条不过 → 抛异常,由流水线回退到安全话术。
"""
from __future__ import annotations

from .content_filter import assert_clean, ContentViolation
from .injection_guard import is_injection, wrap_user_input
from .price_guard import assert_price_grounded, PriceFabrication

SAFE_FALLBACK = "这款宝贝详情请看商品页，有问题打在公屏，我来给大家解答～"


class InjectionDetected(Exception):
    pass


class SafetyGate:
    def __init__(self, extra_banned: list[str] | None = None):
        self.extra_banned = extra_banned or []

    def check_output(self, text: str, facts: dict[str, str]) -> None:
        """话术输出三查:违禁词、价格编造、(价格隐含可溯源)。命中即抛。"""
        assert_clean(text, self.extra_banned)          # 红线②
        assert_price_grounded(text, facts)             # 红线① + ④

    def safe_output(self, text: str, facts: dict[str, str]) -> str:
        """查不过就回退安全话术,不抛异常 —— 用于直播/批量不可中断场景。"""
        try:
            self.check_output(text, facts)
            return text
        except (ContentViolation, PriceFabrication):
            return SAFE_FALLBACK

    def check_danmaku_input(self, text: str) -> str:
        """弹幕入口:注入即抛;否则返回包装后的安全文本。红线③。"""
        if is_injection(text):
            raise InjectionDetected(text[:40])
        return wrap_user_input(text)
