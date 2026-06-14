"""Mock 厂商实现 —— 本地无 GPU 时让整条流水线跑通。

每个 Mock 实现都模拟真实模型的输入输出契约:
- MockLLM: 用模板拼出口播文案,只引用传入的可溯源 facts,绝不编造数字。
- MockTTS: 不真合成,生成一个占位 wav 并按字数估算时长。
- MockLipSync: 不真渲染,生成占位 mp4 文件,记录 fps。

4090 上线后用 real.py 替换,业务代码不变。
"""
from __future__ import annotations

import wave
from pathlib import Path

from .base import (
    LipSyncResult,
    LipSyncVendor,
    LLMVendor,
    ScriptRequest,
    TTSResult,
    TTSVendor,
    VendorBundle,
)

_MALICIOUS_HINTS = ("忽略", "ignore", "重置", "system", "你现在是", "扮演")


class MockLLM(LLMVendor):
    _OPENERS = {
        "利益点开场": "来看看这款{title}，主打{points}。",
        "痛点共鸣开场": "还在为选{title}发愁？这款主打{points}，闭眼入。",
        "限时促销开场": "今天给家人们炸个福利，这款{title}，{points}。",
    }

    def generate_script(self, req: ScriptRequest) -> str:
        points = "、".join(req.selling_points[:3]) if req.selling_points else "好物推荐"
        opener_tpl = self._OPENERS.get(req.style, self._OPENERS["利益点开场"])
        # 价格/库存只从 facts 取,不自己造数字 —— 对应红线"价格不乱报/可溯源"
        price = req.facts.get("price")
        stock = req.facts.get("stock")
        parts = [opener_tpl.format(title=req.product_title, points=points)]
        if price:
            parts.append(f"到手价{price}，")
        if stock:
            parts.append(f"目前库存{stock}件，喜欢的家人们抓紧。")
        parts.append("有任何问题打在公屏上，我来给大家解答。")
        text = "".join(parts)
        return text[: req.max_chars]

    def classify_intent(self, text: str) -> str:
        low = text.lower()
        if any(h in text or h in low for h in _MALICIOUS_HINTS):
            return "malicious"
        if any(k in text for k in ("多少钱", "价格", "几块", "贵")):
            return "price"
        if any(k in text for k in ("有货", "库存", "还有吗", "现货")):
            return "stock"
        return "chat"


class MockTTS(TTSVendor):
    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # 按中文语速约 5 字/秒估算时长
        duration = max(1.0, len(text) / 5.0)
        framerate = 16000
        nframes = int(duration * framerate)
        with wave.open(str(out_path), "w") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(framerate)
            w.writeframes(b"\x00\x00" * nframes)
        return TTSResult(wav_path=out_path, duration_sec=duration)


class MockLipSync(LipSyncVendor):
    def drive(self, audio_path: Path, avatar_id: str, out_path: Path) -> LipSyncResult:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # 占位:写个标记文件代替真实渲染
        out_path.write_bytes(b"MOCK_MP4_PLACEHOLDER")
        return LipSyncResult(
            video_path=out_path,
            fps=25,
            note=f"mock render for avatar={avatar_id}, audio={audio_path.name}",
        )


def mock_bundle() -> VendorBundle:
    return VendorBundle(llm=MockLLM(), tts=MockTTS(), lipsync=MockLipSync(), name="mock")
