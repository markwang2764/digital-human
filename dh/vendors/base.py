"""厂商能力接口层 (VendorAdapter)。

设计目的:把 LLM / TTS / 口型驱动 三类"躯体"能力包成统一接口,
业务流水线只依赖这些抽象类,不依赖具体实现。

- 本地无 GPU 时:用 mock.py 里的 Mock* 实现,流水线照样跑通。
- 4090 开好后:用 real.py 里接 Qwen/CosyVoice/HeyGem 的实现,
  业务代码零改动,只换 factory 里返回的实例。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass
class ScriptRequest:
    """生成口播脚本的输入。"""
    product_title: str
    selling_points: list[str]
    facts: dict[str, str]  # 来自 RAG/真实接口的可溯源事实(含价格/库存)
    style: str = "带货口播"
    max_chars: int = 300


@dataclass
class TTSResult:
    wav_path: Path
    duration_sec: float


@dataclass
class LipSyncResult:
    video_path: Path
    fps: int
    note: str = ""


class LLMVendor(ABC):
    """话术/脚本大脑。"""

    @abstractmethod
    def generate_script(self, req: ScriptRequest) -> str:
        """返回一段口播文案(纯文本)。"""

    @abstractmethod
    def classify_intent(self, text: str) -> str:
        """弹幕意图分类:price/stock/chat/malicious。"""


class TTSVendor(ABC):
    """文字转语音。"""

    @abstractmethod
    def synthesize(self, text: str, out_path: Path) -> TTSResult:
        ...


class LipSyncVendor(ABC):
    """口型驱动 / 数字人视频生成。"""

    @abstractmethod
    def drive(self, audio_path: Path, avatar_id: str, out_path: Path) -> LipSyncResult:
        ...


@dataclass
class VendorBundle:
    """一套厂商实现的集合,流水线只认这个。"""
    llm: LLMVendor
    tts: TTSVendor
    lipsync: LipSyncVendor
    name: str = "mock"
