"""
AMEM — Adaptive Motion Estimation Module
========================================
路侧视角车辆跟踪的自适应运动估计模块，作为对 ByteTrack 卡尔曼滤波的原创二次创新。

把两个改进点合并为单一模块：
  · 子机制 A (CIAN): 用检测置信度调观测噪声 R、用运动一致性调过程噪声 Q（幂变换、免训练）
  · 子机制 B (STE) : 滑窗最小二乘趋势外推，替代重型 Attention-LSTM

通过 monkey-patch 挂载到 boxmot 的 ByteTrack，不修改 boxmot 源码；纯 CPU、免训练。
与 GCDLoss（关联距离改进）完全解耦：AMEM 只改运动模型，不碰匹配代价。

对外主入口：
  install_amem(config)   # 安装 AMEM patch
  uninstall_amem()       # 还原 boxmot 原始符号
"""
from .config import (
    AMEMConfig,
    ABLATION_FACTORIES,
    amem_config,
    baseline_config,
    cian_config,
    config_from_name,
    override,
    ste_config,
)

# install_amem / uninstall_amem 在 patch.py 实现
from .patch import (
    amem_installed,
    amem_session,
    current_config,
    install_amem,
    uninstall_amem,
)

__all__ = [
    "AMEMConfig",
    "ABLATION_FACTORIES",
    "amem_config",
    "baseline_config",
    "cian_config",
    "ste_config",
    "config_from_name",
    "override",
    "install_amem",
    "uninstall_amem",
    "amem_installed",
    "amem_session",
    "current_config",
]
