"""Independent diagnostic candidate: budget the extra high-stage penalty."""
from pathlib import Path
import sys
import numpy as np

from chart._vendor.differentiated_tracker import DifferentiatedByteTrack
from chart._vendor.stagewise_tracker import geometric_cost
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance


def budget_high_penalty(reference, proposed, threshold):
    """Preserve each reference-feasible edge; retain geometric boosts elsewhere.

    Extra penalties use a fraction of the remaining gate margin, not the full
    [0, 1] cost interval. The reference cost remains a lower bound on penalized
    edges. No GT, track ID, scene label, or fitted parameter enters this rule.
    """
    reference = np.asarray(reference)
    proposed = np.asarray(proposed)
    result = proposed.copy()
    eligible = (reference <= threshold) & (proposed > reference)
    relative_penalty = (proposed[eligible] - reference[eligible]) / (1 - reference[eligible])
    result[eligible] = reference[eligible] + (threshold - reference[eligible]) * relative_penalty
    return result


class GateBudgetByteTrack(DifferentiatedByteTrack):
    def _association_cost(self, tracks, detections, stage):
        proposed = super()._association_cost(tracks, detections, stage)
        if stage != 'first' or not tracks or not detections:
            return proposed
        reference = fuse_score(iou_distance(tracks, detections, is_obb=False), detections)
        return budget_high_penalty(reference, proposed, self.match_thresh)


def observed_forecast(history, frame):
    """Past observations give a robust center forecast and motion coherence."""
    times = np.asarray([item[0] for item in history], dtype=float)
    boxes = np.asarray([item[1] for item in history], dtype=float)
    last = boxes[-1]
    center = last[:2].copy()
    reliability = 0.
    if len(boxes) >= 3:
        velocities = np.diff(boxes[:, :2], axis=0) / np.diff(times)[:, None]
        median_velocity = np.median(velocities, axis=0)
        elapsed = frame - times[-1]
        center += elapsed * median_velocity
        path = np.linalg.norm(velocities, axis=1).sum()
        coherence = np.linalg.norm(velocities.sum(axis=0)) / path if path > 0 else 1.
        reliability = ((len(boxes)-2)/(len(boxes)-1)) * coherence / max(elapsed, 1)
    width, height = last[2] * last[3], last[3]
    half = np.array([width, height]) / 2
    return np.r_[center-half, center+half], reliability


class HistorySupportByteTrack(DifferentiatedByteTrack):
    def _association_cost(self, tracks, detections, stage):
        proposed = super()._association_cost(tracks, detections, stage)
        if stage != 'first' or not tracks or not detections:
            return proposed
        forecasts = [observed_forecast(t.observations, self.frame_count) for t in tracks]
        boxes = np.array([item[0] for item in forecasts])
        reliability = np.array([item[1] for item in forecasts])[:, None]
        observed_cost = fuse_score(geometric_cost(boxes,
            np.array([d.xyxy for d in detections]), 'fgcd'), detections)
        proposed = (1-reliability) * proposed + reliability * observed_cost
        reference = fuse_score(iou_distance(tracks, detections, is_obb=False), detections)
        return budget_high_penalty(reference, proposed, self.match_thresh)
