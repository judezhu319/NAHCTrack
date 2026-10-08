"""
GCD 关联距离 patch（独立改进点，与 AMEM 解耦）
=================================================
这是论文的另一个改进点 GCDLoss（Gaussian Combined Distance）的运行时挂载，
逻辑等价于 `代码/bytetrack_gcd.py`，但抽成独立的 install/uninstall 接口，
便于在实验脚本里与 AMEM 正交组合（--variant 控制）。

GCD 只改 ByteTrack 的关联代价（把 IoU 距离换成 GCD-IoU 组合距离），
不碰卡尔曼滤波；AMEM 只改卡尔曼滤波，不碰关联。二者完全独立。

对外接口：
  install_gcd(alpha=0.5)                       # 普通 GCD：替换 iou_distance
  install_gcd(alpha=0.5, focaler=True, d, u)   # Focaler-GCD：对 GCD 相似度做区间重映射
  uninstall_gcd()                              # 还原

Focaler-GCD（本文二次创新）
---------------------------
对 GCD 相似度 S_GCD ∈ (0,1] 做线性区间重映射，把度量分辨率集中到“难关联区间”[d,u]：

    S_GCD^focaler = clip( (S_GCD - d) / (u - d), 0, 1 ),   0 <= d < u <= 1

  - S_GCD >= u  -> 1   （明显匹配，饱和）
  - S_GCD <= d  -> 0   （明显不匹配，饱和）
  - d < S_GCD < u -> 线性拉伸，放大门控阈值附近难区间的判别力

随后与 IoU 加权组合：S = alpha*IoU + (1-alpha)*S_GCD^focaler，Cost = 1 - S。
两阶段关联（高分/低分检测）统一走替换后的 iou_distance，因而自动共用同一改进。
"""
from __future__ import annotations

import numpy as np

_INSTALLED = False
_ORIG = {}
_ALPHA = 0.5
_FOCALER = False
_FD = 0.0    # focaler 下界 d
_FU = 1.0    # focaler 上界 u


def _gcd_batch(bboxes1, bboxes2, eps=1e-7):
    """两组框的 GCD 相似度矩阵（NumPy），值域 [0,1]，越大越相似。"""
    b1 = np.expand_dims(np.asarray(bboxes1, dtype=float), 1)  # (N,1,4)
    b2 = np.expand_dims(np.asarray(bboxes2, dtype=float), 0)  # (1,M,4)

    cx1 = (b1[..., 0] + b1[..., 2]) / 2
    cy1 = (b1[..., 1] + b1[..., 3]) / 2
    cx2 = (b2[..., 0] + b2[..., 2]) / 2
    cy2 = (b2[..., 1] + b2[..., 3]) / 2
    w1 = b1[..., 2] - b1[..., 0]
    h1 = b1[..., 3] - b1[..., 1]
    w2 = b2[..., 2] - b2[..., 0]
    h2 = b2[..., 3] - b2[..., 1]
    dx = cx1 - cx2
    dy = cy1 - cy2

    center_dist1 = (dx / (w1 + eps)) ** 2 + (dy / (h1 + eps)) ** 2
    wh_dist1 = (((w1 - w2) / (w2 + eps)) ** 2 + ((h1 - h2) / (h2 + eps)) ** 2) / 4
    center_dist2 = (dx / (w2 + eps)) ** 2 + (dy / (h2 + eps)) ** 2
    wh_dist2 = (((w1 - w2) / (w1 + eps)) ** 2 + ((h1 - h2) / (h1 + eps)) ** 2) / 4
    gcd_2 = (center_dist1 + wh_dist1 + center_dist2 + wh_dist2) / 2
    return np.exp(-np.sqrt(gcd_2))


def _focaler_remap(sim, d, u, eps=1e-7):
    """Focaler 区间重映射：clip((sim - d) / (u - d), 0, 1)。"""
    return np.clip((sim - d) / max(u - d, eps), 0.0, 1.0)


def _iou_batch(bboxes1, bboxes2, eps=1e-7):
    b1 = np.expand_dims(np.asarray(bboxes1, dtype=float), 1)
    b2 = np.expand_dims(np.asarray(bboxes2, dtype=float), 0)
    xx1 = np.maximum(b1[..., 0], b2[..., 0])
    yy1 = np.maximum(b1[..., 1], b2[..., 1])
    xx2 = np.minimum(b1[..., 2], b2[..., 2])
    yy2 = np.minimum(b1[..., 3], b2[..., 3])
    w = np.maximum(0.0, xx2 - xx1)
    h = np.maximum(0.0, yy2 - yy1)
    inter = w * h
    area1 = (b1[..., 2] - b1[..., 0]) * (b1[..., 3] - b1[..., 1])
    area2 = (b2[..., 2] - b2[..., 0]) * (b2[..., 3] - b2[..., 1])
    return inter / (area1 + area2 - inter + eps)


def _gcd_iou_distance(atracks, btracks, is_obb=False):
    """替代 boxmot iou_distance：cost = 1 - (alpha*IoU + (1-alpha)*GCD)。"""
    if (len(atracks) > 0 and isinstance(atracks[0], np.ndarray)) or (
        len(btracks) > 0 and isinstance(btracks[0], np.ndarray)
    ):
        atlbrs = atracks
        btlbrs = btracks
    else:
        atlbrs = [t.xyxy for t in atracks]
        btlbrs = [t.xyxy for t in btracks]
    if len(atlbrs) == 0 or len(btlbrs) == 0:
        return np.zeros((len(atlbrs), len(btlbrs)), dtype=np.float32)
    iou = _iou_batch(atlbrs, btlbrs)
    gcd = _gcd_batch(atlbrs, btlbrs)
    if _FOCALER:
        gcd = _focaler_remap(gcd, _FD, _FU)
    sim = _ALPHA * iou + (1 - _ALPHA) * gcd
    return (1.0 - sim).astype(np.float32)


def install_gcd(alpha: float = 0.5, focaler: bool = False,
                d: float = 0.0, u: float = 1.0) -> None:
    """安装 GCD / Focaler-GCD 关联距离 patch（替换 matching.iou_distance 与 bytetrack 模块引用）。

    Args:
        alpha   : IoU 与 GCD 的加权系数（sim = alpha*IoU + (1-alpha)*GCD）。
        focaler : True 时启用 Focaler 区间重映射（本文二次创新）。
        d, u    : focaler 区间下/上界，需满足 0 <= d < u <= 1。
    """
    global _INSTALLED, _ALPHA, _FOCALER, _FD, _FU
    if _INSTALLED:
        uninstall_gcd()
    import chart._vendor.boxmot.trackers.bytetrack.bytetrack as bt_mod
    import chart._vendor.boxmot.utils.matching as match_mod
    if not hasattr(match_mod, "iou_distance"):
        raise RuntimeError("GCD patch failed: boxmot.utils.matching.iou_distance 不存在")

    _ALPHA = float(alpha)
    _FOCALER = bool(focaler)
    _FD = float(d)
    _FU = float(u)
    if _FOCALER and not (0.0 <= _FD < _FU <= 1.0):
        raise ValueError(f"Focaler 区间非法: d={_FD}, u={_FU}（要求 0<=d<u<=1）")

    _ORIG["match.iou_distance"] = match_mod.iou_distance
    _ORIG["bt.iou_distance"] = getattr(bt_mod, "iou_distance", None)
    _ORIG["_match_mod"] = match_mod
    _ORIG["_bt_mod"] = bt_mod

    match_mod.iou_distance = _gcd_iou_distance
    bt_mod.iou_distance = _gcd_iou_distance
    _INSTALLED = True
    if _FOCALER:
        print(f"[GCD] installed: iou_distance -> Focaler-GCD-IoU "
              f"(alpha={_ALPHA}, d={_FD}, u={_FU})")
    else:
        print(f"[GCD] installed: iou_distance -> GCD-IoU (alpha={_ALPHA})")


def uninstall_gcd() -> None:
    global _INSTALLED, _FOCALER
    if not _INSTALLED:
        return
    _ORIG["_match_mod"].iou_distance = _ORIG["match.iou_distance"]
    if _ORIG["bt.iou_distance"] is not None:
        _ORIG["_bt_mod"].iou_distance = _ORIG["bt.iou_distance"]
    _ORIG.clear()
    _INSTALLED = False
    _FOCALER = False
    print("[GCD] uninstalled (iou_distance 已还原)")


def gcd_installed() -> bool:
    return _INSTALLED
