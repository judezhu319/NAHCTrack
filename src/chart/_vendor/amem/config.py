"""
AMEM 配置模块
================
AMEM (Adaptive Motion Estimation Module) 自适应运动估计模块的超参数与消融开关。

本模块定义 `AMEMConfig` dataclass，集中管理两个子机制的全部超参：
  - 子机制 A (CIAN): 置信度/一致性自适应噪声调节
  - 子机制 B (STE) : 滑窗解析趋势外推修正

并提供 4 个工厂函数对应消融四档：
  - baseline_config() : 中性模式，数值等价 GCD-ByteTrack 基线（关闭 AMEM 全部自适应）
  - cian_config()     : 仅自适应噪声（子机制 A）
  - ste_config()      : 仅时序修正（子机制 B）
  - amem_config()     : 完整 AMEM（A + B 合并）

注意：AMEM 只改运动模型（卡尔曼滤波 predict/update），不碰关联距离。
关联距离 (IoU / GCD) 的改进由独立的 GCDLoss 模块负责，二者通过实验脚本的
--variant 开关正交组合，互不耦合。
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass
class AMEMConfig:
    """AMEM 超参数与开关。所有默认值取自 design.md 的可配置参数表。"""

    # ============ 总开关 / 消融模式 ============
    enable_cian: bool = True   # 子机制 A：自适应噪声调节
    enable_ste: bool = True    # 子机制 B：滑窗趋势外推
    neutral: bool = False      # True → 强制等价基线（所有缩放恒等、w_ste=0）

    # ============ CIAN — 观测噪声 R 自适应 ============
    # r_scale(c) = clip( ((1+c0)/(1+c))^beta_R , r_min, r_max )
    c0: float = 0.5            # 参考置信度
    beta_R: float = 1.5        # R 幂变换指数（越大越陡峭）
    r_min: float = 0.5         # R 缩放下界
    r_max: float = 4.0         # R 缩放上界

    # ============ CIAN — 过程噪声 Q 自适应 ============
    # q_scale(rho) = clip( rho^beta_Q , q_min, q_max )
    # rho = 归一化马氏新息能量（d^2 / dof），rho>>1 表示机动/突变
    beta_Q: float = 0.5        # Q 幂变换指数（0.5=开方，温和）
    q_min: float = 0.5         # Q 缩放下界
    q_max: float = 10.0        # Q 缩放上界

    # ============ STE — 滑窗趋势外推 ============
    window: int = 5            # 滑动窗口长度 W
    min_window: int = 3        # 历史不足此值 → 退化为纯 KF 预测
    w_base: float = 0.3        # STE 融合基础权重
    w_ste_max: float = 0.6     # STE 融合权重上限（避免完全抛弃 KF）
    ste_min_miss: int = 1      # STE 激活所需的最小连续丢失帧数（>=1 才外推；
                               # 调大可让 STE 只在确实遮挡/长时间漏检时介入，避免
                               # 在简单场景的单帧抖动上误触发而扰动准确的 KF 预测）

    # ============ 小目标策略 ============
    small_size_thresh: float = 64.0   # 框高 h 低于此值视为小目标（像素）
    small_target_boost: float = 1.3   # 小目标 STE 权重增益
    small_q_damp: float = 0.7         # 小目标 Q 缩放阻尼（更平滑）

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        """基本合法性校验，防止误配置导致数值不稳定。"""
        if not (0.0 <= self.c0 <= 1.0):
            raise ValueError(f"c0 必须在 [0,1]，当前 {self.c0}")
        if self.r_min <= 0 or self.r_max <= 0 or self.r_min > self.r_max:
            raise ValueError(f"非法 R 缩放界: [{self.r_min}, {self.r_max}]")
        if self.q_min <= 0 or self.q_max <= 0 or self.q_min > self.q_max:
            raise ValueError(f"非法 Q 缩放界: [{self.q_min}, {self.q_max}]")
        if self.window < 2:
            raise ValueError(f"window 至少为 2，当前 {self.window}")
        if not (2 <= self.min_window <= self.window):
            raise ValueError(
                f"min_window 必须在 [2, window]，当前 {self.min_window}（window={self.window}）"
            )
        if not (0.0 <= self.w_base <= 1.0) or not (0.0 <= self.w_ste_max <= 1.0):
            raise ValueError("w_base / w_ste_max 必须在 [0,1]")
        if self.beta_R < 0 or self.beta_Q < 0:
            raise ValueError("幂变换指数必须非负")

    # ---- 便捷属性：是否实际启用各子机制（考虑 neutral 总开关） ----

    @property
    def cian_active(self) -> bool:
        """CIAN 是否实际生效（neutral 模式下一律关闭）。"""
        return self.enable_cian and not self.neutral

    @property
    def ste_active(self) -> bool:
        """STE 是否实际生效（neutral 模式下一律关闭）。"""
        return self.enable_ste and not self.neutral

    def describe(self) -> str:
        """返回单行配置摘要，便于日志记录与实验归档。"""
        if self.neutral:
            return "AMEM[neutral] (≡ baseline)"
        parts = []
        if self.cian_active:
            parts.append(f"CIAN(c0={self.c0},βR={self.beta_R},βQ={self.beta_Q})")
        if self.ste_active:
            parts.append(f"STE(W={self.window},w_base={self.w_base})")
        if not parts:
            return "AMEM[all-off] (≡ baseline)"
        return "AMEM[" + " + ".join(parts) + "]"


# ============================================================
# 消融四档工厂
# ============================================================

def baseline_config() -> AMEMConfig:
    """中性基线：等价 GCD-ByteTrack 的原始固定噪声卡尔曼滤波。

    用于验证 patch 本身无副作用（Property 9 中性等价）。
    """
    return AMEMConfig(neutral=True)


def cian_config() -> AMEMConfig:
    """仅自适应噪声（子机制 A），关闭趋势外推。"""
    return AMEMConfig(enable_cian=True, enable_ste=False, neutral=False)


def ste_config() -> AMEMConfig:
    """仅时序修正（子机制 B，免训练解析），关闭噪声自适应。"""
    return AMEMConfig(enable_cian=False, enable_ste=True, neutral=False)


def amem_config() -> AMEMConfig:
    """完整 AMEM：自适应噪声 + 趋势外推合并。"""
    return AMEMConfig(enable_cian=True, enable_ste=True, neutral=False)


# 消融配置名 → 工厂 映射，供实验脚本 --variant 解析
ABLATION_FACTORIES = {
    "baseline": baseline_config,   # 原始 KF（配合原始 IoU 即 GCD-ByteTrack 基线）
    "cian": cian_config,           # 仅 AMEM-噪声
    "ste": ste_config,             # 仅 AMEM-外推
    "amem": amem_config,           # 完整 AMEM
}


def config_from_name(name: str) -> AMEMConfig:
    """按消融档名构造配置，未知名报错。"""
    key = name.lower()
    if key not in ABLATION_FACTORIES:
        raise ValueError(
            f"未知 AMEM 消融档 '{name}'，可选: {list(ABLATION_FACTORIES)}"
        )
    return ABLATION_FACTORIES[key]()


def override(cfg: AMEMConfig, **kwargs) -> AMEMConfig:
    """基于现有配置生成调参副本（用于超参搜索），保持原配置不可变语义。"""
    return replace(cfg, **kwargs)
