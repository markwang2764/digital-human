"""真实厂商实现 —— 4090 上线后填充。

这是 GPU 接入点。本地无 GPU / 未装 torch 时不会被导入(见 factory.py 延迟导入)。
每个类的 TODO 标了对接哪个开源模型,契约与 base.py 完全一致,
所以 pipeline 业务代码不需要任何改动。
"""
from __future__ import annotations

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


class QwenLLM(LLMVendor):
    """TODO(D4-D20): 接 Qwen3 + LoRA 微调权重 (vLLM 推理)。"""

    def __init__(self, model_path: str = "Qwen3-7B-lora"):
        self.model_path = model_path
        # TODO: 初始化 vLLM / transformers pipeline

    def generate_script(self, req: ScriptRequest) -> str:
        raise NotImplementedError("接 Qwen3 推理:把 req.facts 作为唯一可引用事实写进 prompt")

    def classify_intent(self, text: str) -> str:
        raise NotImplementedError("接 Qwen3 或小分类模型")


class CosyVoiceTTS(TTSVendor):
    """TODO(D5-D7): 接 CosyVoice2 克隆音色,流式/批量合成。"""

    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        raise NotImplementedError("接 CosyVoice2 推理,输出 wav")


class HeyGemLipSync(LipSyncVendor):
    """TODO(D2-D8): 接 HeyGem/Duix 离线生成 (线B) 或 MuseTalk (线A)。"""

    def drive(self, audio_path: Path, avatar_id: str, out_path: Path) -> LipSyncResult:
        raise NotImplementedError("接 HeyGem 推理,音频+形象→口播视频")


def real_bundle() -> VendorBundle:
    return VendorBundle(
        llm=QwenLLM(),
        tts=CosyVoiceTTS(),
        lipsync=HeyGemLipSync(),
        name="real",
    )
