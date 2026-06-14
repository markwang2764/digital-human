"""厂商工厂:按环境变量 DH_VENDOR 切换 mock / real。

本地默认 mock;4090 上线后设 DH_VENDOR=real 即用真实模型,业务代码零改动。
"""
from __future__ import annotations

import os

from .base import VendorBundle
from .mock import mock_bundle


def get_vendors() -> VendorBundle:
    mode = os.environ.get("DH_VENDOR", "mock").lower()
    if mode == "real":
        # 延迟导入,避免本地没装 torch 时报错
        from .real import real_bundle

        return real_bundle()
    return mock_bundle()
