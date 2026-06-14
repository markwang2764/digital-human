"""商品知识库 RAG (本地简版,接口对齐 pgvector)。

本地实现:把商品事实存成 JSON,检索用关键词打分(无需向量库/GPU)。
上线 pgvector:替换 ProductStore 的 search 实现为向量检索即可,
对外接口 (add/get/search/get_facts) 不变。

红线相关:get_facts 返回的字段就是"唯一可信事实源",
价格/库存/承诺只能从这里取 —— 对应安全红线"可溯源"与"价格不乱报"。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Product:
    pid: str
    title: str
    selling_points: list[str]
    facts: dict[str, str]  # price/stock/material/... 结构化可溯源事实
    category: str = ""

    def text_blob(self) -> str:
        return " ".join([self.title, self.category, *self.selling_points, *self.facts.values()])


class ProductStore:
    def __init__(self, data_path: Path):
        self.data_path = data_path
        self._items: dict[str, Product] = {}
        if data_path.exists():
            self.load()

    def load(self) -> None:
        raw = json.loads(self.data_path.read_text(encoding="utf-8"))
        self._items = {p["pid"]: Product(**p) for p in raw}

    def save(self) -> None:
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(p) for p in self._items.values()]
        self.data_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def add(self, product: Product) -> None:
        self._items[product.pid] = product

    def get(self, pid: str) -> Product | None:
        return self._items.get(pid)

    def search(self, query: str, top_k: int = 3) -> list[Product]:
        """本地关键词打分检索。pgvector 上线后换成向量召回。"""
        scored: list[tuple[int, Product]] = []
        for p in self._items.values():
            blob = p.text_blob()
            score = sum(1 for ch in set(query) if ch in blob)
            if score:
                scored.append((score, p))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [p for _, p in scored[:top_k]]

    def get_facts(self, pid: str) -> dict[str, str]:
        """唯一可信事实源。价格/库存/承诺只能从这里取。"""
        p = self._items.get(pid)
        return dict(p.facts) if p else {}

    def all_pids(self) -> list[str]:
        return list(self._items)
