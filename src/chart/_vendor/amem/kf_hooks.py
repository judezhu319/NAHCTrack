"""
CIAN — 卡尔曼滤波 Q/R 注入钩子（子机制 A 的 KF 层实现）
=========================================================
本模块提供「替换版」的 KF 方法工厂。patch.py 会用这些工厂生成的函数
替换 boxmot `KalmanFilterXYAH` 的对应方法，从而把 CIAN 的自适应缩放
注入到卡尔曼滤波的预测/更新两步。

设计要点（详见 design.md §上下文注入）：
  · 缩放因子通过 KF 实例上的私有属性传入，避免改 KF 方法签名：
      kf._amem_q_scale : 本帧该 track 的 Q 缩放（predict 前由 STrack.multi_predict 写入）
      kf._amem_conf    : 本帧该 track 的检测置信度（update 前由 STrack.update 写入）
  · 协方差 = diag(std^2)，对 std 乘 √scale 即对协方差乘 scale，保持对角半正定（Property 4）。
  · 未注入属性 / CIAN 未激活时，缩放退化为 1.0，等价 boxmot 原始固定噪声（Property 9）。

被替换的 3 个 KF 方法：
  · _get_process_noise_std       —— 单目标 predict 的过程噪声 Q（逐 track 预测路径）
  · _get_multi_process_noise_std —— 向量化 multi_predict 的过程噪声 Q（兜底保持一致）
  · project                      —— update 的观测噪声 R（NSA 路径）
"""
from __future__ import annotations

import math

import numpy as np

from .config import AMEMConfig
from .noise import r_scale_from_conf

# 注入属性名（与 patch.py 约定一致）
ATTR_Q_SCALE = "_amem_q_scale"
ATTR_CONF = "_amem_conf"


def make_get_process_noise_std(orig_method, cfg: AMEMConfig):
    """生成替换版 `_get_process_noise_std`（单目标 predict 的 Q）。

    读取 kf._amem_q_scale，对原始 std_pos / std_vel 乘 √q_scale。
    q_scale 已在 STrack.multi_predict 里结合运动一致性 + 小目标阻尼算好。
    """

    def _patched(self, mean):
        std_pos, std_vel = orig_method(self, mean)
        if not cfg.cian_active:
            return std_pos, std_vel
        q_scale = float(getattr(self, ATTR_Q_SCALE, 1.0))
        if q_scale == 1.0:
            return std_pos, std_vel
        factor = math.sqrt(max(q_scale, 0.0))  # √scale 作用于 std（Property 4）
        std_pos = [s * factor for s in std_pos]
        std_vel = [s * factor for s in std_vel]
        return std_pos, std_vel

    return _patched


def make_get_multi_process_noise_std(orig_method, cfg: AMEMConfig):
    """生成替换版 `_get_multi_process_noise_std`（向量化 multi_predict 的 Q）。

    AMEM 主路径走逐 track 单目标 predict（见 patch.py），此处为兜底：
    若仍走向量化路径，用 kf._amem_q_scale（可为标量或与 batch 等长的数组）缩放。
    缺失时退化为原始行为。
    """

    def _patched(self, mean):
        std_pos, std_vel = orig_method(self, mean)
        if not cfg.cian_active:
            return std_pos, std_vel
        q_scale = getattr(self, ATTR_Q_SCALE, None)
        if q_scale is None:
            return std_pos, std_vel
        q_scale = np.asarray(q_scale, dtype=float)
        q_scale = np.where(np.isfinite(q_scale) & (q_scale > 0), q_scale, 1.0)
        factor = np.sqrt(q_scale)  # 形状需可广播到 mean[:,3] 即 (N,)
        std_pos = [np.asarray(s, dtype=float) * factor for s in std_pos]
        std_vel = [np.asarray(s, dtype=float) * factor for s in std_vel]
        return std_pos, std_vel

    return _patched


def make_project(orig_method, cfg: AMEMConfig):
    """生成替换版 `project`（update 的观测噪声 R，NSA 路径）。

    boxmot 原 project 内部用 `_get_measurement_noise_std` 得到 std，再经 NSA
    `(1-confidence)` 缩放。AMEM 改为：用 kf._amem_conf 经幂变换 r_scale，对投影
    协方差额外乘 r_scale（等价对 R 的 std 乘 √r_scale）。

    实现方式：调用原 project（confidence 仍按基线传 0，即不启用线性 NSA），
    得到 projected_mean 与 projected_cov = H P H^T + R0；再把"额外观测噪声项"
    (r_scale - 1) * R0_innovation 加回。由于无法从返回值里拆出纯 R0，这里采用
    更稳妥的做法：直接重算 R0 的对角 std 并按 r_scale 注入。

    为避免依赖 boxmot 私有实现细节的脆弱拆分，这里复刻 boxmot project 的结构：
      projected_mean = H @ mean
      projected_cov  = H P H^T + diag((√r_scale * std)^2)
    其中 std 来自 self._get_measurement_noise_std(mean, confidence=0)。
    """

    def _patched(self, mean, covariance, confidence: float = 0.0):
        if not cfg.cian_active:
            return orig_method(self, mean, covariance, confidence)

        conf = float(getattr(self, ATTR_CONF, cfg.c0))
        r_scale = float(r_scale_from_conf(conf, cfg))
        if r_scale == 1.0:
            return orig_method(self, mean, covariance, confidence)

        # 复刻 boxmot BaseKalmanFilter.project 的结构，注入 √r_scale 到观测噪声 std
        std = self._get_measurement_noise_std(mean, confidence)
        factor = math.sqrt(max(r_scale, 0.0))  # √scale 作用于 std → R 乘 r_scale
        std = [factor * s for s in std]
        innovation_cov = np.diag(np.square(std))

        proj_mean = np.dot(self._update_mat, mean)
        proj_cov = np.linalg.multi_dot(
            (self._update_mat, covariance, self._update_mat.T)
        )
        return proj_mean, proj_cov + innovation_cov

    return _patched
