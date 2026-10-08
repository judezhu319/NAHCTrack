"""Causal calibration of historical overlap using past prediction errors."""
import numpy as np
from dataclasses import replace
from chart._vendor.coupled_iou import CoupledIoUTracker
from chart._vendor.temporal_iou import TemporalIoUTracker, tube_components, history_overlap_bounds, interval_projection
from chart._vendor.temporal_iou import bounded_reference, fixed_area_iou, protected_recovery
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState


def reference_samples(history, count=3):
    history = list(history)
    scores = []
    for end in range(max(4, len(history)-count), len(history)):
        frame, box, _ = history[end]
        temporal, _, weight = tube_components(box, box[None], history[:end], frame)
        if weight > 0:
            scores.append(float(temporal[0]))
    return np.asarray(scores if scores else [1.], float)


def reference_overlap(history, count=3):
    return float(np.median(reference_samples(history, count)))


def calibration_band(lower, upper, samples):
    """Propagate the observed calibration range through interval division."""
    q_min, q_max = np.min(samples), np.max(samples)
    lo = np.minimum(lower/q_max, 1.) if q_max > 0 else np.zeros_like(lower)
    hi = np.minimum(upper/q_min, 1.) if q_min > 0 else np.ones_like(upper)
    return lo, hi


def calibrated_overlap(ordinary, temporal, reliability, reference, kind):
    if kind == 'innovation':
        # Past out-of-sample agreement scales how much history can correct IoU.
        return ordinary+reliability*(np.minimum(temporal, reference)-reference*ordinary)
    if kind == 'ratio':
        # A model's typical past overlap sets its geometric evidence scale.
        if reference <= np.finfo(float).eps:
            return ordinary.copy()
        supported = np.minimum(temporal/reference, 1.)
        return (1-reliability)*ordinary + reliability*supported
    if kind == 'weight':
        weight = reliability*reference
        return (1-weight)*ordinary + weight*temporal
    raise ValueError(kind)


class CalibratedSupportTracker(CoupledIoUTracker):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.calibration_cache = {}
        self.calibration_range_cache = {}

    def _reference_samples(self, track_id, count):
        history = self.anchors.get(track_id, [])
        stamp = history[-1][0] if history else -1
        key = (track_id, count)
        entry = self.calibration_range_cache.get(key)
        if entry is None or entry[0] != stamp:
            entry = (stamp, reference_samples(history, count))
            self.calibration_range_cache[key] = entry
        return entry[1]

    def _reference(self, track_id, count):
        history = self.anchors.get(track_id, [])
        stamp = history[-1][0] if history else -1
        key = (track_id, count)
        entry = self.calibration_cache.get(key)
        if entry is None or entry[0] != stamp:
            entry = (stamp, reference_overlap(history, count))
            self.calibration_cache[key] = entry
        return entry[1]

    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if not mode.startswith('cal_') or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        _, kind, count = mode.split('_')
        raw = iou_distance(tracks, detections, is_obb=False)
        ordinary = 1-raw
        boxes = np.asarray([d.xyxy for d in detections])
        similarity = []
        lower, upper, strengths = [], [], []
        for i, t in enumerate(tracks):
            history = self.anchors.get(t.id, [])
            q = self._reference(t.id, int(count))
            temporal, _, reliability = tube_components(t.xyxy, boxes, history, self.frame_count)
            if kind in ('interval', 'local', 'band', 'soft'):
                lo, hi = history_overlap_bounds(boxes, history, self.frame_count)
                if kind == 'band':
                    lo, hi = calibration_band(lo, hi, self._reference_samples(t.id, int(count)))
                elif q > np.finfo(float).eps:
                    lo, hi = np.minimum(lo/q, 1.), np.minimum(hi/q, 1.)
                else:
                    lo, hi = np.zeros_like(lo), np.ones_like(hi)
                lower.append(lo); upper.append(hi)
                strengths.append(reliability * q)
            else:
                similarity.append(calibrated_overlap(ordinary[i], temporal, reliability, q,
                                                     'ratio' if kind == 'residual' else kind))
        if kind in ('interval', 'local', 'band', 'soft'):
            similarity = interval_projection(ordinary, np.asarray(lower), np.asarray(upper), exclusive=True)
            if kind in ('local', 'band', 'soft'):
                # Historical calibration ranks spatially feasible low-score
                # candidates; it cannot promote a separate neighboring object.
                similarity = spatially_feasible_projection(ordinary, similarity)
            if kind == 'soft':
                similarity = reliability_weighted_projection(ordinary, similarity, np.asarray(strengths)[:, None])
        cost = 1-np.clip(np.asarray(similarity), 0, 1)
        if stage == 'first':
            cost = fuse_score(cost, detections)
            predicted = np.asarray([t.xyxy for t in tracks])
            support = np.asarray([bounded_reference(self.trusted_observations.get(t.id),
                                                   self.frame_count, t.xyxy) for t in tracks])
            recovery = fuse_score(1-fixed_area_iou(predicted, support, boxes), detections)
            lost = np.broadcast_to(np.asarray([t.state == TrackState.Lost for t in tracks])[:, None], raw.shape)
            if kind == 'residual':
                old = self.research
                self.research = replace(old, high='confirmed_lost')
                try:
                    reference = TemporalIoUTracker._association_cost(self, tracks, detections, stage)
                finally:
                    self.research = old
                cost = protected_recovery(reference, cost, self.match_thresh, lost)[0]
            else:
                cost = protected_recovery(cost, recovery, self.match_thresh, lost)[0]
        return cost


def spatially_feasible_projection(ordinary, proposal, threshold=.5):
    return np.where(ordinary >= threshold, proposal, np.minimum(ordinary, proposal))


def reliability_weighted_projection(ordinary, proposal, strength):
    return ordinary + strength * (proposal - ordinary)
