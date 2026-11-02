"""A shared calibrated-interval IoU kernel for both association stages."""
import sys
from pathlib import Path

import numpy as np

from chart._vendor.horizon_calibration import HorizonCalibrationTracker
from chart._vendor.fast_geometry import tube_components, history_overlap_bounds
from chart._vendor.temporal_iou import dominant_reassignment, bounded_reference, fixed_area_iou, protected_recovery
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance


def calibrated_interval(temporal, lower, upper, reference, width):
    """Width zero gives point support; width one gives the full anchor range."""
    reference = np.asarray(reference, dtype=float)
    valid = reference > np.finfo(float).eps
    numerator_lo = (1-width)*temporal + width*lower
    numerator_hi = (1-width)*temporal + width*upper
    lo = np.divide(numerator_lo, reference, out=np.zeros_like(numerator_lo), where=valid)
    hi = np.divide(numerator_hi, reference, out=np.ones_like(numerator_hi), where=valid)
    return np.clip(lo, 0., 1.), np.clip(hi, 0., 1.)


def calibrated_interval_iou(ordinary, temporal, lower, upper, reference,
                            strength, width, *, exclusive=False, min_boost_iou=0.):
    """Blend current IoU with its projection onto calibrated history support.

    The low-score policy restricts upward corrections to spatially feasible,
    historically separated candidates. Downward corrections remain available.
    """
    lo, hi = calibrated_interval(temporal, lower, upper, reference, width)
    projected = np.clip(ordinary, lo, hi)
    allowed = ordinary >= min_boost_iou
    if exclusive:
        for i in range(len(ordinary)):
            rivals = np.delete(hi, i, axis=0)
            if len(rivals):
                allowed[i] &= lo[i] > rivals.max(axis=0)
    projected = np.where(allowed, projected, np.minimum(ordinary, projected))
    return (1-strength)*ordinary + strength*projected


class UnifiedIoUTracker(HorizonCalibrationTracker):
    """Keep lifecycle and assignment policies; replace both similarity kernels."""

    def _stage_reference(self, track_id, forecast):
        active = self.horizon_active
        self.horizon_active = forecast
        try:
            return self._reference(track_id, 4)
        finally:
            self.horizon_active = active

    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if mode not in ('unified_high_3', 'unified_low_3') or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        raw = iou_distance(tracks, detections, is_obb=False)
        ordinary = 1-raw
        boxes = np.asarray([d.xyxy for d in detections])
        evidence, bounds, reliability, reference = [], [], [], []
        for track in tracks:
            history = self.anchors.get(track.id, [])
            temporal, _, weight = tube_components(track.xyxy, boxes, history, self.frame_count)
            evidence.append(temporal)
            bounds.append(history_overlap_bounds(boxes, history, self.frame_count))
            reliability.append(weight)
            reference.append(self._stage_reference(track.id, forecast=stage == 'first'))
        temporal = np.asarray(evidence)
        lower = np.asarray([b[0] for b in bounds])
        upper = np.asarray([b[1] for b in bounds])
        weight = np.asarray(reliability)[:, None]
        q = np.asarray(reference)[:, None]

        if stage == 'second':
            similarity = calibrated_interval_iou(
                ordinary, temporal, lower, upper, q, 1., 1.,
                exclusive=True, min_boost_iou=.5)
            return 1-np.clip(similarity, 0., 1.)

        # The original high-stage policy first fixes supported primary pairs,
        # then considers calibrated evidence on the remaining lost-track graph.
        primary = calibrated_interval_iou(ordinary, temporal, lower, upper, 1., weight, 0.)
        proposal = fuse_score(1-np.clip(primary, 0., 1.), detections)
        active = np.asarray([t.state == TrackState.Tracked for t in tracks])
        selected = dominant_reassignment(
            fuse_score(raw, detections), proposal, self.match_thresh, active,
            lower, upper, temporal >= .3)
        predicted = np.asarray([t.xyxy for t in tracks])
        support = np.asarray([bounded_reference(self.trusted_observations.get(t.id),
                                               self.frame_count, t.xyxy) for t in tracks])
        recovery = fuse_score(1-fixed_area_iou(predicted, support, boxes), detections)
        lost = np.broadcast_to(np.asarray([t.state == TrackState.Lost for t in tracks])[:, None], raw.shape)
        selected = protected_recovery(selected, recovery, self.match_thresh, lost)[0]
        similarity = calibrated_interval_iou(ordinary, temporal, lower, upper, q, weight, 0.)
        calibrated = fuse_score(1-np.clip(similarity, 0., 1.), detections)
        return protected_recovery(selected, calibrated, self.match_thresh, lost)[0]
