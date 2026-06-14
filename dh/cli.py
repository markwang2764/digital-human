"""线B 流水线 CLI。

用法:
  # 全量商品,每个出默认数量条
  python -m dh.cli

  # 指定商品出 5 条
  python -m dh.cli --pid SKU001 --n 5

  # 4090 上线后接真实模型
  DH_VENDOR=real python -m dh.cli --pid SKU001
"""
from __future__ import annotations

import argparse
from pathlib import Path

from dh.pipeline.video_pipeline import VideoPipeline
from dh.rag.store import ProductStore
from dh.safety.gate import SafetyGate
from dh.vendors.factory import get_vendors

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "products.json"
OUT = ROOT / "output"


def main() -> None:
    ap = argparse.ArgumentParser(description="线B:商品→脚本→TTS→口型→成片 批量流水线")
    ap.add_argument("--pid", help="只处理指定商品;不填则全量")
    ap.add_argument("--n", type=int, default=None, help="每个商品出几条短视频")
    args = ap.parse_args()

    vendors = get_vendors()
    store = ProductStore(DATA)
    pipe = VideoPipeline(vendors, store, OUT, gate=SafetyGate())

    print(f"[vendor={vendors.name}] 输出目录: {OUT}")
    if args.pid:
        arts = pipe.make_batch(args.pid, args.n)
    else:
        arts = pipe.make_all(args.n)

    if not arts:
        print("没有产出,检查 --pid 是否存在。")
        return

    print(f"\n共产出 {len(arts)} 条:")
    for a in arts:
        flag = "✓安全" if a.safe else "⚠️已回退安全话术"
        print(f"  [{a.pid} v{a.variant}] {flag}  {a.video_path}")
        print(f"      文案: {a.script}")


if __name__ == "__main__":
    main()
