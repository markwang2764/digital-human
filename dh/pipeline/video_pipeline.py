"""线B 批量视频流水线:商品 → 脚本 → TTS → 口型 → 成片。

一条命令把一个商品变成多条口播短视频。本地 mock 模式可全程跑通,
4090 上线后设 DH_VENDOR=real 即接真实模型,业务代码零改动。

每段产出都过安全门(SafetyGate),价格只来自 RAG facts。
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from dh.rag.store import ProductStore
from dh.safety.gate import SafetyGate
from dh.vendors.base import ScriptRequest, VendorBundle


@dataclass
class VideoArtifact:
    pid: str
    variant: int
    script: str
    wav_path: Path
    video_path: Path
    safe: bool  # 脚本是否通过安全门(False=被回退成安全话术)


class VideoPipeline:
    def __init__(
        self,
        vendors: VendorBundle,
        store: ProductStore,
        out_dir: Path,
        gate: SafetyGate | None = None,
        avatar_id: str = "default",
    ):
        self.v = vendors
        self.store = store
        self.out_dir = out_dir
        self.gate = gate or SafetyGate()
        self.avatar_id = avatar_id

    def _styles(self) -> list[str]:
        # 同一商品的多条脚本变体:不同开场风格
        return ["利益点开场", "痛点共鸣开场", "限时促销开场"]

    def make_one(self, pid: str, variant: int, style: str) -> VideoArtifact | None:
        product = self.store.get(pid)
        if product is None:
            return None
        facts = self.store.get_facts(pid)  # 唯一可信事实源

        req = ScriptRequest(
            product_title=product.title,
            selling_points=product.selling_points,
            facts=facts,
            style=style,
        )
        raw = self.v.llm.generate_script(req)
        # 过安全门:不过则回退安全话术(不中断批量)
        script = self.gate.safe_output(raw, facts)
        safe = script == raw

        base = self.out_dir / pid / f"v{variant}"
        wav = self.v.tts.synthesize(script, base.with_suffix(".wav"))
        vid = self.v.lipsync.drive(wav.wav_path, self.avatar_id, base.with_suffix(".mp4"))

        return VideoArtifact(
            pid=pid,
            variant=variant,
            script=script,
            wav_path=wav.wav_path,
            video_path=vid.video_path,
            safe=safe,
        )

    def make_batch(self, pid: str, n: int | None = None) -> list[VideoArtifact]:
        """一个商品 → 多条短视频。"""
        styles = self._styles()
        n = n or len(styles)
        out: list[VideoArtifact] = []
        for i in range(n):
            art = self.make_one(pid, i + 1, styles[i % len(styles)])
            if art:
                out.append(art)
        return out

    def make_all(self, n_per_product: int | None = None) -> list[VideoArtifact]:
        """全量商品批量出片。"""
        out: list[VideoArtifact] = []
        for pid in self.store.all_pids():
            out.extend(self.make_batch(pid, n_per_product))
        return out
