"""The fixed paper configuration and its three-factor ablations."""
from dataclasses import dataclass


@dataclass(frozen=True)
class TrackerConfig:
    """Switch CIAN (A), high-score HC-IoU (B), and low-score HC-IoU (C).

    All thresholds and history policies remain those of the paper. This class
    deliberately exposes only the three factors used in the factorial study.
    """

    cian: bool = True
    high_stage: bool = True
    low_stage: bool = True

    def __post_init__(self):
        if any(type(value) is not bool for value in
               (self.cian, self.high_stage, self.low_stage)):
            raise TypeError("Ablation switches must be bool values")

    @classmethod
    def from_ablation(cls, name: str) -> "TrackerConfig":
        """Create one of: baseline, A, B, C, AB, AC, BC, ABC."""
        if not isinstance(name, str):
            raise ValueError("Ablation must be baseline, A, B, C, AB, AC, BC, or ABC")
        key = name.upper()
        if key not in ("BASELINE", "A", "B", "C", "AB", "AC", "BC", "ABC"):
            raise ValueError("Ablation must be baseline, A, B, C, AB, AC, BC, or ABC")
        return cls(False, False, False) if key == "BASELINE" else cls(
            "A" in key, "B" in key, "C" in key)

    @property
    def ablation(self) -> str:
        return ("A" * self.cian + "B" * self.high_stage + "C" * self.low_stage) or "baseline"
