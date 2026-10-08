"""
CIAN — 自适应噪声调节（子机制 A）
==================================
纯函数实现，不依赖 boxmot；供 patch.py 在 KF 的 predict/update 钩子中调用。

公式（详见 design.md §子机制A）：
  · R 自适应: r_scale(c)   = clip( ((1+c0)/(1+c))^beta_R , r_min, r_max )   关于 c 单调不增
  · Q 自适应: q_scale(rho) = clip( rho^beta_Q , q_min, q_max )              关于 rho 单调不减
  · 小目标  : 框高 < small_size_thresh 时 q_scale *= small_q_damp（更平滑）

物理解释：
  · 检测置信度低（雨雪/遮挡/模糊）→ 观测不可靠 → 增大 R → 滤波更信预测
  · 运动不一致 rho 大（机动/变道）→ 匀速假设失效 → 增大 Q → 滤波更快跟随观测
  · 小目标框小、位移相对框尺寸偏大 → 阻尼 Q → 更强平滑、抑制框抖动

所有函数对 NaN/Inf 输入做保护，回退到中性值 1.0，保证数值稳定（Property 3）。
"""
from __future__ import annotations

from typing import Union

import numpy as np

from .config import AMEMConfig

Number = Union[float, np.ndarray]

# 中性缩放因子：CIAN 关闭或输入异常时返回，等价 boxmot 原始固定噪声
NEUTRAL_SCALE = 1.0


def _sanitize(x: Number, fallback: float) -> np.ndarray:
    """把输入转 float 数组，并把 NaN/Inf 替换为 fallback。返回至少 0 维的 ndarray。"""
    arr = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(arr)):
        arr = np.where(np.isfinite(arr), arr, fallback)
    return arr


def r_scale_from_conf(conf: Number, cfg: AMEMConfig) -> Number:
    """观测噪声 R 的自适应缩放因子。

    r_scale(c) = clip( ((1 + c0) / (1 + c))^beta_R , r_min, r_max )

    关于 c 单调不增（Property 1）：c↑ → 比值↓ → r_scale↓ → R 减小 → 更信观测；
    c↓ → r_scale↑ → R 增大 → 更信预测（对应需求 2.1 / 2.2 / 6.1 / 6.3）。

    Args:
        conf: 检测置信度 c ∈ [0,1]，标量或数组。
        cfg : AMEM 配置。
    Returns:
        与 conf 同形状的缩放因子（标量输入返回 float）。CIAN 未激活时恒返回 1.0。
    """
    if not cfg.cian_active:
        return NEUTRAL_SCALE if np.isscalar(conf) else np.ones_like(
            np.asarray(conf, dtype=float)
        )

    c = _sanitize(conf, fallback=cfg.c0)
    c = np.clip(c, 0.0, 1.0)  # 置信度物理范围
    ratio = (1.0 + cfg.c0) / (1.0 + c)
    scale = np.power(ratio, cfg.beta_R)
    scale = np.clip(scale, cfg.r_min, cfg.r_max)
    return float(scale) if np.isscalar(conf) or scale.ndim == 0 else scale


def q_scale_from_consistency(rho: Number, cfg: AMEMConfig) -> Number:
    """过程噪声 Q 的自适应缩放因子。

    q_scale(rho) = clip( rho^beta_Q , q_min, q_max )

    rho = 归一化马氏新息能量 (d^2 / dof)。rho≈1 表示观测与匀速预测吻合；
    rho>>1 表示机动/变道/突变。关于 rho 单调不减（Property 2）：
    rho↑ → q_scale↑ → Q 增大 → 滤波更快跟随机动（对应需求 2.3）。

    Args:
        rho: 归一化新息能量（≥0），标量或数组。
        cfg: AMEM 配置。
    Returns:
        与 rho 同形状的缩放因子。CIAN 未激活时恒返回 1.0。
    """
    if not cfg.cian_active:
        return NEUTRAL_SCALE if np.isscalar(rho) else np.ones_like(
            np.asarray(rho, dtype=float)
        )

    r = _sanitize(rho, fallback=1.0)
    r = np.maximum(r, 0.0)  # 新息能量非负
    scale = np.power(r, cfg.beta_Q)
    scale = np.clip(scale, cfg.q_min, cfg.q_max)
    return float(scale) if np.isscalar(rho) or scale.ndim == 0 else scale


def apply_small_target(q_scale: Number, box_h: Number, cfg: AMEMConfig) -> Number:
    """小目标分支：对 Q 缩放追加阻尼，使小目标运动估计更平滑（抑制框抖动）。

    当框高 box_h < small_size_thresh 时，q_scale *= small_q_damp（默认 0.7，更平滑）。
    大目标不变。CIAN 未激活时原样返回（对应需求 5.1）。

    Args:
        q_scale: 由 q_scale_from_consistency 得到的 Q 缩放因子。
        box_h  : 框高 h（像素），标量或数组，与 q_scale 同形状。
        cfg    : AMEM 配置。
    Returns:
        追加小目标阻尼后的 Q 缩放因子。下界仍受 q_min 约束。
    """
    if not cfg.cian_active:
        return q_scale

    qs = _sanitize(q_scale, fallback=1.0)
    h = _sanitize(box_h, fallback=cfg.small_size_thresh)
    is_small = h < cfg.small_size_thresh
    damped = np.where(is_small, qs * cfg.small_q_damp, qs)
    # 阻尼后仍不低于 q_min，保持数值稳定（Property 3）
    damped = np.clip(damped, cfg.q_min, cfg.q_max)
    scalar_in = np.isscalar(q_scale) and np.isscalar(box_h)
    return float(damped) if scalar_in or damped.ndim == 0 else damped
