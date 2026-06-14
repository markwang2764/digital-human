"""违禁词 / 绝对化用语过滤 —— 红线②:内容不违规。

命中即拦截。词库可扩展(上线前由运营补全平台敏感词)。
"""
from __future__ import annotations

# 广告法绝对化用语 + 常见违规表述(MVP 基础集,上线由运营扩充)
BANNED_WORDS = [
    "最", "第一", "国家级", "顶级", "极品", "最佳", "最好", "最低价",
    "包治", "根治", "百分百", "100%有效", "绝对", "唯一", "首选",
    "永久", "立刻见效", "无副作用", "纯天然无添加",
]


class ContentViolation(Exception):
    def __init__(self, word: str, text: str):
        self.word = word
        super().__init__(f"内容违规:命中违禁词「{word}」 in: {text[:40]}")


def find_violations(text: str, extra: list[str] | None = None) -> list[str]:
    """返回所有命中的违禁词(不抛异常,用于检测)。"""
    words = BANNED_WORDS + (extra or [])
    return [w for w in words if w in text]


def assert_clean(text: str, extra: list[str] | None = None) -> None:
    """命中即抛 ContentViolation —— 用于输出层硬拦截。"""
    hits = find_violations(text, extra)
    if hits:
        raise ContentViolation(hits[0], text)
