"""
AMEM — monkey-patch 集成层
===========================
把 CIAN + STE 挂载到 boxmot 的 ByteTrack，不修改 boxmot 源码。

包装/替换 5 个符号（详见 design.md §Integration）：
  · STrack.update                                —— update 前算 ρ；写 kf._amem_conf；update 后缓存 ρ、重置 miss_streak
  · STrack.multi_predict (staticmethod)          —— 逐 track 预测：注入 q_scale + STE 融合 + miss_streak 维护
  · KalmanFilterXYAH._get_process_noise_std      —— 读 _amem_q_scale，对 std 乘 √q_scale（kf_hooks）
  · KalmanFilterXYAH._get_multi_process_noise_std—— 向量化兜底（kf_hooks）
  · KalmanFilterXYAH.project                     —— 读 _amem_conf，对 std 乘 √r_scale（kf_hooks）

上下文注入：per-track 的置信度/一致性通过 KF 实例私有属性 (_amem_conf / _amem_q_scale)
传入，绕开 KF 方法签名限制；用完即清除，避免污染共享 KF 实例。

对外接口：
  install_amem(config)   # 原子安装；缺符号即 raise（不静默回退）
  uninstall_amem()       # 完全还原，支持同进程切换基线/AMEM
  amem_installed()       # 查询当前是否已安装
  amem_session(config)   # 上下文管理器，with 块内启用 AMEM
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Dict, Optional

import numpy as np

from .config import AMEMConfig
from . import extrapolate as _ste
from . import kf_hooks
from .kf_hooks import ATTR_CONF, ATTR_Q_SCALE
from .noise import apply_small_target, q_scale_from_consistency

# ============ 模块级状态 ============
_INSTALLED: bool = False
_CONFIG: Optional[AMEMConfig] = None
_ORIGINALS: Dict[str, object] = {}

_DOF = 4              # 量测维度（x,y,a,h），用于归一化马氏新息
_VH_INDEX = 7         # 非 OBB 状态 [x,y,a,h,vx,vy,va,vh] 中 vh 的下标


def _import_boxmot_symbols():
    """延迟导入 boxmot 符号（避免包导入期强依赖 boxmot）。"""
    from chart._vendor.boxmot.trackers.bytetrack.bytetrack import STrack
    from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState
    from chart._vendor.boxmot.motion.kalman_filters.xyah import KalmanFilterXYAH
    return STrack, TrackState, KalmanFilterXYAH


# ============ 替换版 STrack.multi_predict ============

def _make_multi_predict(STrack, TrackState, cfg: AMEMConfig):
    """生成替换版 multi_predict：向量化批预测 + CIAN(Q)向量注入 + STE 仅作用于丢失轨迹。

    性能与质量双优化（相对早期逐轨迹循环版）：
      1) CIAN 的 per-track Q 缩放向量化：一次性算全部轨迹的 q_scale 向量，借 boxmot
         向量化 `_get_multi_process_noise_std` 的广播一次算完批预测（O(N) 矩阵运算，
         而非 N 次 Python 单目标 predict），密集场景（MOT20 上千候选轨迹）下提速显著。
      2) STE 只对"遮挡/漏检期"轨迹施加：STE 的设计目的是在纯预测期外推趋势；对正常
         匹配（state==Tracked 且 miss_streak==0）的轨迹施加反而扰动准确的 KF 预测。
         故仅对 state!=Tracked 或 miss_streak>=1 的轨迹做趋势外推融合，既减少调用、
         又让 STE 精准作用于遮挡场景（最大化方法在 MOT20 拥挤遮挡下的优势）。
    """

    shared_kalman = STrack.shared_kalman
    VH = _VH_INDEX

    def _patched(stracks):
        if not stracks:
            return

        multi_mean = np.asarray([st.mean.copy() for st in stracks])
        multi_cov = np.asarray([st.covariance for st in stracks])

        # 非 Tracked 态把高度速度 vh 清零（与 boxmot 原语义一致）
        for i, st in enumerate(stracks):
            if st.state != TrackState.Tracked:
                multi_mean[i][VH] = 0

        # ---- CIAN: 向量化 per-track Q 缩放（运动一致性 + 小目标阻尼） ----
        if cfg.cian_active:
            rho = np.array([getattr(st, "_amem_consistency", 1.0) for st in stracks],
                           dtype=float)
            q_scale = q_scale_from_consistency(rho, cfg)              # (N,) 向量
            box_h = multi_mean[:, 3]
            q_scale = apply_small_target(q_scale, box_h, cfg)         # (N,) 向量
            setattr(shared_kalman, ATTR_Q_SCALE, np.asarray(q_scale, dtype=float))
        try:
            multi_mean, multi_cov = shared_kalman.multi_predict(multi_mean, multi_cov)
        finally:
            if hasattr(shared_kalman, ATTR_Q_SCALE):
                delattr(shared_kalman, ATTR_Q_SCALE)

        # ---- STE: 仅对遮挡/漏检期轨迹做趋势外推融合 ----
        if cfg.ste_active:
            min_miss = max(1, int(getattr(cfg, "ste_min_miss", 1)))
            for i, st in enumerate(stracks):
                miss = int(getattr(st, "_amem_miss_streak", 0))
                # 仅在确实遮挡/长时间漏检（连续丢失 >= ste_min_miss）时介入，
                # 不扰动正常匹配轨迹的 KF 预测（最大化方法在真实遮挡下的优势）。
                if miss < min_miss:
                    continue
                ste = _ste.trend_extrapolate(
                    getattr(st, "history_observations", None), cfg)
                if ste is not None:
                    ste_box, fit_q = ste
                    multi_mean[i][:4] = _ste.fuse_predict(
                        multi_mean[i], ste_box, fit_q, miss, cfg)

        for i, st in enumerate(stracks):
            st.mean = multi_mean[i]
            st.covariance = multi_cov[i]
            # 进入下一帧的"已丢失帧数"+1；匹配成功会在 update 里清零
            st._amem_miss_streak = int(getattr(st, "_amem_miss_streak", 0)) + 1

    return _patched


# ============ 替换版 STrack.update ============

def _make_update(STrack, cfg: AMEMConfig):
    """生成包装版 update：update 前用预测均值算归一化马氏新息 ρ（供下一帧 Q 自适应），
    update 期间注入检测置信度做 R 自适应，update 后缓存 ρ 并重置 miss_streak。"""

    orig_update = _ORIGINALS["STrack.update"]

    def _patched(self, new_track, frame_id):
        kf = self.kalman_filter

        # ---- 1) 计算运动一致性 ρ（用 update 前的预测 mean/cov 与本帧观测） ----
        rho = 1.0
        if cfg.cian_active and self.mean is not None:
            try:
                meas = np.asarray(new_track.xyah, dtype=float).reshape(1, -1)
                d2 = kf.gating_distance(self.mean, self.covariance, meas, metric="maha")[0]
                rho = float(d2) / _DOF
                if not np.isfinite(rho):
                    rho = 1.0
            except Exception:
                rho = 1.0

        # ---- 2) 注入检测置信度做 R 自适应，执行原始 update ----
        if cfg.cian_active:
            setattr(kf, ATTR_CONF, float(new_track.conf))
        try:
            orig_update(self, new_track, frame_id)
        finally:
            if hasattr(kf, ATTR_CONF):
                delattr(kf, ATTR_CONF)

        # ---- 3) 缓存 ρ 供下一帧 Q 自适应；匹配成功 → miss_streak 清零 ----
        self._amem_consistency = rho
        self._amem_miss_streak = 0

    return _patched


# ============ 安装 / 卸载 ============

def install_amem(config: AMEMConfig) -> None:
    """安装 AMEM monkey-patch（原子操作）。

    先校验全部目标符号存在，再统一替换；任一缺失即 raise，不留下部分替换状态
    （Property 13）。重复安装会先卸载再装新配置。
    """
    global _INSTALLED, _CONFIG

    if _INSTALLED:
        uninstall_amem()

    STrack, TrackState, KalmanFilterXYAH = _import_boxmot_symbols()

    # ---- 存在性 / 类型校验（全部通过才动手） ----
    required = {
        "STrack.update": getattr(STrack, "update", None),
        "STrack.multi_predict": getattr(STrack, "multi_predict", None),
        "KalmanFilterXYAH._get_process_noise_std": getattr(
            KalmanFilterXYAH, "_get_process_noise_std", None
        ),
        "KalmanFilterXYAH._get_multi_process_noise_std": getattr(
            KalmanFilterXYAH, "_get_multi_process_noise_std", None
        ),
        "KalmanFilterXYAH.project": getattr(KalmanFilterXYAH, "project", None),
    }
    missing = [name for name, sym in required.items() if not callable(sym)]
    if missing:
        raise RuntimeError(
            f"AMEM patch failed: 目标符号缺失或不可调用: {missing}. "
            f"boxmot 版本可能不兼容，请检查 ByteTrack/KalmanFilterXYAH 实现。"
        )

    # ---- 保存原始符号 ----
    _ORIGINALS.clear()
    _ORIGINALS["STrack.update"] = required["STrack.update"]
    _ORIGINALS["STrack.multi_predict"] = required["STrack.multi_predict"]
    _ORIGINALS["KF._get_process_noise_std"] = required[
        "KalmanFilterXYAH._get_process_noise_std"
    ]
    _ORIGINALS["KF._get_multi_process_noise_std"] = required[
        "KalmanFilterXYAH._get_multi_process_noise_std"
    ]
    _ORIGINALS["KF.project"] = required["KalmanFilterXYAH.project"]
    _ORIGINALS["_STrack_cls"] = STrack
    _ORIGINALS["_KF_cls"] = KalmanFilterXYAH

    _CONFIG = config

    # ---- 替换 KF 钩子（Q/R 注入） ----
    KalmanFilterXYAH._get_process_noise_std = kf_hooks.make_get_process_noise_std(
        _ORIGINALS["KF._get_process_noise_std"], config
    )
    KalmanFilterXYAH._get_multi_process_noise_std = (
        kf_hooks.make_get_multi_process_noise_std(
            _ORIGINALS["KF._get_multi_process_noise_std"], config
        )
    )
    KalmanFilterXYAH.project = kf_hooks.make_project(_ORIGINALS["KF.project"], config)

    # ---- 替换 STrack 方法 ----
    STrack.update = _make_update(STrack, config)
    STrack.multi_predict = staticmethod(_make_multi_predict(STrack, TrackState, config))

    _INSTALLED = True
    print(f"[AMEM] installed: {config.describe()}")


def uninstall_amem() -> None:
    """还原 boxmot 原始符号，完全卸载 AMEM。"""
    global _INSTALLED, _CONFIG

    if not _INSTALLED:
        return

    STrack = _ORIGINALS.get("_STrack_cls")
    KalmanFilterXYAH = _ORIGINALS.get("_KF_cls")

    if STrack is not None:
        STrack.update = _ORIGINALS["STrack.update"]
        STrack.multi_predict = staticmethod(_ORIGINALS["STrack.multi_predict"])
    if KalmanFilterXYAH is not None:
        KalmanFilterXYAH._get_process_noise_std = _ORIGINALS["KF._get_process_noise_std"]
        KalmanFilterXYAH._get_multi_process_noise_std = _ORIGINALS[
            "KF._get_multi_process_noise_std"
        ]
        KalmanFilterXYAH.project = _ORIGINALS["KF.project"]

    _ORIGINALS.clear()
    _CONFIG = None
    _INSTALLED = False
    print("[AMEM] uninstalled (boxmot 原始符号已还原)")


def amem_installed() -> bool:
    """返回当前是否已安装 AMEM patch。"""
    return _INSTALLED


def current_config() -> Optional[AMEMConfig]:
    """返回当前生效的 AMEM 配置（未安装时 None）。"""
    return _CONFIG


@contextmanager
def amem_session(config: AMEMConfig):
    """上下文管理器：with 块内启用 AMEM，退出时自动还原。"""
    install_amem(config)
    try:
        yield
    finally:
        uninstall_amem()
