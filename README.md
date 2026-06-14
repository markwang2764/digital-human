# digital-human · 电商数字人(线B 批量视频流水线)

两个月双线计划里"线B 视频创造"的可运行骨架。**本地无 GPU 即可全程跑通**(mock 模式),
4090 上线后设 `DH_VENDOR=real` 接真实模型,业务代码零改动。

## 快速开始

```bash
cd digital-human

# 全量商品批量出片(mock 模式,无需 GPU)
python -m dh.cli

# 单个商品出多条变体
python -m dh.cli --pid SKU001 --n 3

# 跑安全红线 golden test
python tests/test_safety_redlines.py
```

## 流水线

```
商品(RAG facts) → LLM出脚本 → [安全门] → TTS配音 → 口型驱动 → 成片.mp4
                                  ↑
                  4条红线:价格不乱报/不违规/防注入/可溯源
```

## 目录结构

| 路径 | 作用 |
|---|---|
| `dh/vendors/base.py` | LLM/TTS/LipSync 三类**厂商接口**(VendorAdapter) |
| `dh/vendors/mock.py` | 本地 mock 实现,流水线脱离 GPU 跑通 |
| `dh/vendors/real.py` | **GPU 接入点**:接 Qwen/CosyVoice/HeyGem 的 TODO 骨架 |
| `dh/vendors/factory.py` | 按 `DH_VENDOR` 环境变量切 mock/real |
| `dh/rag/store.py` | 商品知识库(本地 JSON,接口对齐 pgvector) |
| `dh/data/products.json` | 样例商品 |
| `dh/safety/` | 4 条安全红线 + 统一安全门 SafetyGate |
| `dh/pipeline/video_pipeline.py` | 线B 批量流水线 |
| `dh/cli.py` | 命令行入口 |
| `tests/test_safety_redlines.py` | 红线 golden test(必须 100% 拦截) |

## 4 条安全红线(写进质检 check,不可回归)

1. **价格不乱报**:文案里的价格数字必须能在 RAG facts 的价格字段找到,否则拦截(`price_guard.py`)
2. **内容不违规**:违禁词/绝对化用语命中即拦截(`content_filter.py`)
3. **防注入**:弹幕注入特征命中即拦截 + 输入隔离包装(`injection_guard.py`)
4. **可溯源**:价格/库存只从 `ProductStore.get_facts()` 取,LLM 不许凭记忆编造

> 流水线只调 `SafetyGate`,不直接碰单条红线。脚本不过门 → 回退安全话术,不中断批量。

## GPU 上线步骤(4090 就绪后)

1. 在 `dh/vendors/real.py` 填充三个 `NotImplementedError`:
   - `QwenLLM.generate_script` → 接 Qwen3+LoRA(vLLM),把 `req.facts` 作为唯一可引用事实写进 prompt
   - `CosyVoiceTTS.synthesize` → 接 CosyVoice2 克隆音色
   - `HeyGemLipSync.drive` → 接 HeyGem/Duix 离线生成
2. `DH_VENDOR=real python -m dh.cli --pid SKU001`
3. 业务代码(pipeline/safety/rag)无需改动

## 下一步(对应每日计划)

- D8:`real.py` 接通 HeyGem,线B 出第一条真实视频
- D10:成片加字幕/封面(FFmpeg)——在 pipeline 后追加一个成片阶段
- D11:`ProductStore.search` 换成 pgvector 向量检索
- D16-17:字幕/BGM/转场模板化,单品一键出多条
