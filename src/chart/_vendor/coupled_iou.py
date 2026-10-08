"""Development candidates for continuity-bounded temporal overlap.

Only causal observations enter association. Detector caches, CIAN, output boxes,
thresholds and CLEAR evaluation remain unchanged.
"""
from pathlib import Path
import sys
import numpy as np

from chart._vendor.temporal_iou import (TemporalIoUTracker, anchor_model, history_overlap_bounds,
                          interval_projection, tube_components)
from chart._vendor.differentiated_tracker import iou_components
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance, linear_assignment


def recent_bounds(detections, history, frame, window=6):
    """Transport recent measurements with a robust, local boundary velocity."""
    history = list(history)[-window:]
    d = np.asarray(detections, float).reshape(-1, 4)
    if len(history) < 3:
        return np.zeros(len(d)), np.zeros(len(d)), 0.
    time = np.asarray([x[0] for x in history], float)
    boxes = np.asarray([x[1] for x in history], float)
    dt = np.diff(time)
    velocities = np.diff(boxes, axis=0)/dt[:, None]
    velocity = np.median(velocities, axis=0)
    transported = boxes + (frame-time)[:, None]*velocity
    valid = np.all(transported[:, 2:] > transported[:, :2], axis=1)
    if not valid.any():
        return np.zeros(len(d)), np.zeros(len(d)), 0.
    values = iou_components(transported[valid], d)[4]
    size = np.median(boxes[:, 2:]-boxes[:, :2], axis=0)
    norm = np.r_[size, size]
    error = np.median(np.abs(velocities-velocity)/norm)
    gap = frame-time[-1]
    span = time[-1]-time[0]
    reliability = np.exp(-error*gap)*min(1., span/max(gap, 1))
    return values.min(axis=0), values.max(axis=0), reliability


def continuity_interval(ordinary, lower, upper, recent_upper, recent_weight, relief):
    """Relax a long-history rejection only with overlapping recent support."""
    upper = upper + relief*recent_weight*np.maximum(recent_upper-upper, 0)
    return lower, np.maximum(lower, np.clip(upper, 0, 1))


def relaxed_interval(ordinary, lower, upper, strength):
    proposal = interval_projection(ordinary, lower, upper, exclusive=True)
    return np.clip(ordinary + strength*(proposal-ordinary), 0, 1)


class CoupledIoUTracker(TemporalIoUTracker):
    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if not mode.startswith('env_') or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        # env_<strength-percent>_<recent-relief-percent>_<policy>
        _, strength, relief, policy = mode.split('_')
        strength, relief = float(strength)/100, float(relief)/100
        raw = iou_distance(tracks, detections, is_obb=False)
        ordinary = 1-raw
        boxes = np.asarray([d.xyxy for d in detections])
        lower, upper, short_upper, short_weight = [], [], [], []
        for t in tracks:
            h = self.anchors.get(t.id, [])
            lo, hi = history_overlap_bounds(boxes, h, self.frame_count)
            _, recent, weight = recent_bounds(boxes, h, self.frame_count)
            lower.append(lo); upper.append(hi)
            short_upper.append(recent); short_weight.append(weight)
        lower, upper = continuity_interval(
            ordinary, np.asarray(lower), np.asarray(upper), np.asarray(short_upper),
            np.asarray(short_weight)[:, None], relief)
        similarity = relaxed_interval(ordinary, lower, upper, strength)
        proposed = 1-similarity
        threshold = self.match_thresh if stage == 'first' else .5
        reference = raw
        if stage == 'first':
            proposed = fuse_score(proposed, detections)
            reference = fuse_score(raw, detections)
        if policy == 'free':
            return proposed
        if policy == 'keep':
            # Keep feasible incumbents unless the interval rejects them. A
            # challenger must have separated geometric support to take a box.
            pairs, _, _ = linear_assignment(reference, thresh=threshold)
            eligible = np.ones_like(raw, dtype=bool)
            for i, j in pairs:
                if proposed[i, j] <= threshold:
                    eligible[:, j] = lower[:, j] > upper[i, j]
                    eligible[i, j] = True
            return np.where(eligible, proposed, 1.)
        raise ValueError(policy)
