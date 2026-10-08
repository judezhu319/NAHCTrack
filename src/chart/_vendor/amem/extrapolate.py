"""
STE — 滑窗解析趋势外推（子机制 B）
==================================
纯函数实现，不依赖 boxmot；替代原 Attention-LSTM 的免训练解析方案。

核心思想（详见 design.md §子机制B）：
  对每条轨迹的近期历史观测，在固定长度滑动窗口 W 内对 [cx, cy, w, h] 四个分量
  各做一阶最小二乘线性拟合，闭式外推下一帧位置；用拟合优度 R² 衡量趋势可信度。
  在遮挡/漏检的纯预测期，把 STE 外推与 KF 预测做凸组合融合：
    · 拟合越好（R²↑）越信 STE
    · 连续丢失越久（miss_streak↑）越信趋势外推（遮挡/恶劣天气维持轨迹）
    · 小目标额外加权（抑制框抖动）

复杂度 O(W)，与历史总帧数无关（Property 8）。窗口不足退化纯 KF（Property 5）。
输出强制 w>0, h>0（Property 7）。融合权重恒在 [0, w_ste_max]（Property 6）。
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

import numpy as np

from .config import AMEMConfig

_MIN_SIZE = 1e-4  # 宽高下界，保证几何合法


def _xyxy_to_cxcywh(boxes: np.ndarray) -> np.ndarray:
    """(N,4) xyxy → (N,4) [cx, cy, w, h]。"""
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    w = np.maximum(x2 - x1, _MIN_SIZE)
    h = np.maximum(y2 - y1, _MIN_SIZE)
    cx = x1 + w / 2.0
    cy = y1 + h / 2.0
    return np.stack([cx, cy, w, h], axis=1)


def _lstsq_extrapolate_1d(values: np.ndarray) -> Tuple[float, float]:
    """对一维序列 values[t], t=0..W-1 做一阶最小二乘，外推 t=W 处的值。

    返回 (s_hat, r2)：外推值 与 拟合优度 R²（∈[0,1]，常数序列定义为 1）。
    闭式解，O(W)。
    """
    n = len(values)
    t = np.arange(n, dtype=float)
    t_mean = t.mean()
    v_mean = values.mean()
    dt = t - t_mean
    denom = np.dot(dt, dt)
    if denom <= 1e-12:  # 时间无变化（理论上不会，n>=2 时 denom>0）
        return float(v_mean), 1.0
    slope = np.dot(dt, values - v_mean) / denom
    intercept = v_mean - slope * t_mean
    s_hat = slope * n + intercept  # 外推 t = W(=n)

    # 拟合优度 R² = 1 - SS_res / SS_tot
    pred = slope * t + intercept
    ss_res = np.sum((values - pred) ** 2)
    ss_tot = np.sum((values - v_mean) ** 2)
    if ss_tot <= 1e-12:  # 常数序列，完美拟合
        r2 = 1.0
    else:
        r2 = 1.0 - ss_res / ss_tot
    return float(s_hat), float(max(0.0, min(1.0, r2)))


def trend_extrapolate(
    history_xyxy: Sequence[np.ndarray], cfg: AMEMConfig
) -> Optional[Tuple[np.ndarray, float]]:
    """对轨迹历史观测做滑窗趋势外推。

    Args:
        history_xyxy: 历史观测框序列（每个 (4,) xyxy），时间升序。通常取自
                      STrack.history_observations。
        cfg: AMEM 配置。
    Returns:
        (box_cxcywh_hat, fit_quality)：外推的下一帧 [cx,cy,w,h] 与平均 R²；
        若历史不足 min_window 或 STE 未激活，返回 None（调用方退化为纯 KF）。
    """
    if not cfg.ste_active:
        return None
    if history_xyxy is None or len(history_xyxy) < cfg.min_window:
        return None

    # 取最近 W 帧
    recent = list(history_xyxy)[-cfg.window:]
    boxes = np.asarray(recent, dtype=float)
    if boxes.ndim != 2 or boxes.shape[1] < 4:
        return None
    if not np.all(np.isfinite(boxes)):
        return None

    cxcywh = _xyxy_to_cxcywh(boxes[:, :4])

    s_hat = np.empty(4, dtype=float)
    r2s = np.empty(4, dtype=float)
    for j in range(4):
        s_hat[j], r2s[j] = _lstsq_extrapolate_1d(cxcywh[:, j])

    # 几何合法：宽高为正（Property 7）
    s_hat[2] = max(s_hat[2], _MIN_SIZE)
    s_hat[3] = max(s_hat[3], _MIN_SIZE)

    fit_quality = float(np.mean(r2s))
    return s_hat, fit_quality


def _miss_gain(miss_streak: int) -> float:
    """连续丢失帧数 → 趋势信任增益 m(miss)，∈[1, 2]，随丢失增多饱和。

    miss=0 → 1.0；丢失越久越信趋势外推（遮挡/漏检维持），上限 2.0 防过冲。
    """
    m = 1.0 + 0.25 * max(0, int(miss_streak))
    return float(min(m, 2.0))


def compute_w_ste(
    fit_quality: float, miss_streak: int, box_h: float, cfg: AMEMConfig
) -> float:
    """计算 STE 融合权重 w_ste = clip( w_base · g(fit) · m(miss) · small_boost, 0, w_ste_max )。

    - g(fit) = fit_quality（拟合优度，∈[0,1]），拟合越好越信 STE
    - m(miss) = _miss_gain(miss_streak)，丢失越久越信趋势
    - small_boost：小目标（h<阈值）× small_target_boost
    恒在 [0, w_ste_max]（Property 6）。
    """
    if not cfg.ste_active:
        return 0.0
    g = max(0.0, min(1.0, float(fit_quality)))
    m = _miss_gain(miss_streak)
    small_boost = cfg.small_target_boost if float(box_h) < cfg.small_size_thresh else 1.0
    w = cfg.w_base * g * m * small_boost
    return float(max(0.0, min(cfg.w_ste_max, w)))


def fuse_predict(
    kf_pred_xyah: np.ndarray,
    ste_box_cxcywh: Optional[np.ndarray],
    fit_quality: float,
    miss_streak: int,
    cfg: AMEMConfig,
) -> np.ndarray:
    """把 STE 外推与 KF 预测的位置/尺寸做凸组合融合，返回融合后的 xyah 均值前 4 维。

    KF 状态为 [x, y, a, h, ...]（a=w/h）；STE 给的是 [cx, cy, w, h]。
    融合在 [cx, cy, w, h] 空间进行后再转回 [x, y, a, h]，保证与 KF 状态语义一致。

    Args:
        kf_pred_xyah: KF 预测均值（≥4 维），前 4 维 [x, y, a, h]。
        ste_box_cxcywh: trend_extrapolate 的外推 [cx,cy,w,h]；None 表示无 STE。
        fit_quality: 平均拟合优度。
        miss_streak: 连续未匹配帧数。
        cfg: AMEM 配置。
    Returns:
        融合后的前 4 维 [x, y, a, h] 副本（其余维度由调用方保留）。窗口不足/未激活
        时原样返回 KF 的前 4 维（Property 5）。宽高恒正（Property 7）。
    """
    out = np.array(kf_pred_xyah[:4], dtype=float).copy()
    if ste_box_cxcywh is None or not cfg.ste_active:
        # 退化纯 KF；仍保证宽高为正
        out[3] = max(out[3], _MIN_SIZE)
        out[2] = max(out[2], _MIN_SIZE / max(out[3], _MIN_SIZE))
        return out

    box_h = float(kf_pred_xyah[3])
    w_ste = compute_w_ste(fit_quality, miss_streak, box_h, cfg)
    if w_ste <= 0.0:
        out[3] = max(out[3], _MIN_SIZE)
        return out

    # KF 前 4 维 [x,y,a,h] → [cx,cy,w,h]
    kf_h = max(float(kf_pred_xyah[3]), _MIN_SIZE)
    kf_w = max(float(kf_pred_xyah[2]) * kf_h, _MIN_SIZE)
    kf_cxcywh = np.array([kf_pred_xyah[0], kf_pred_xyah[1], kf_w, kf_h], dtype=float)

    ste = np.asarray(ste_box_cxcywh, dtype=float)
    fused = (1.0 - w_ste) * kf_cxcywh + w_ste * ste  # 凸组合（Property 6）

    fused_w = max(fused[2], _MIN_SIZE)
    fused_h = max(fused[3], _MIN_SIZE)
    # [cx,cy,w,h] → [x,y,a,h]
    out[0] = fused[0]
    out[1] = fused[1]
    out[2] = fused_w / fused_h  # a = w/h
    out[3] = fused_h
    return out
