"""History-relative overlap with causal competition across confidence stages."""
import numpy as np
from dataclasses import replace
from chart._vendor.temporal_calibration import CalibratedSupportTracker
from chart._vendor.temporal_iou import TemporalIoUTracker, tube_components
from chart._vendor.differentiated_tracker import iou_components
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState
from chart._vendor.boxmot.utils.matching import iou_distance


def relative_overlap(ordinary, evidence, alternative, power):
    """An unavailable or weaker alternative leaves current overlap unchanged."""
    denominator = np.maximum(evidence, alternative)
    ratio = np.divide(evidence, denominator, out=np.ones_like(evidence), where=denominator > 0)
    return ordinary * ratio**power


def stage_evidence(temporal, confidence, use_confidence, continuing_episode):
    if use_confidence and not continuing_episode:
        return temporal*confidence
    return temporal


def complementary_evidence(temporal, confidence):
    """Favor certain observations while preserving geometry near the split."""
    return temporal / np.sqrt(np.maximum(1-confidence, np.finfo(float).eps))


def mutual_low_support(current, temporal, active):
    eligible = (current >= .5) & active[:, None]
    for i in range(len(current)):
        rivals = temporal[active & (np.arange(len(current)) != i)]
        strongest = rivals.max(axis=0) if len(rivals) else np.zeros(current.shape[1])
        eligible[i] &= temporal[i] > strongest
    return eligible


def qualified_low_support(current, temporal, continuing=False):
    eligible = current >= .5
    if not continuing:
        eligible &= temporal >= .5
    return eligible


class CrossStageOverlapTracker(CalibratedSupportTracker):
    def _update_impl(self, dets, img=None, embs=None):
        low = (dets[:, 4] > self.min_conf) & (dets[:, 4] < self.track_thresh)
        self.low_boxes = dets[low, :4].copy()
        self.low_confidences = dets[low, 4].copy()
        self.low_indices = np.flatnonzero(low)
        self.reservations = {}
        self.deferrals = {}
        self.bridges = getattr(self, 'bridges', set())
        result = super()._update_impl(dets, img, embs)
        self.bridges.intersection_update(
            t.id for t in self.active_tracks
            if t.end_frame == self.frame_count and t.conf < self.track_thresh)
        return result

    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if not mode.startswith('cross_') or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        if stage == 'second':
            # A low-score observation that caused first-stage deferral retains
            # its current overlap; other observations face the history interval.
            kind = mode.removeprefix('cross_')
            old = self.research
            self.research = replace(old, low='cal_interval_3' if kind in ('calibrated', 'bridgecal') else 'interval_exclusive')
            try:
                cost = super()._association_cost(tracks, detections, stage)
            finally:
                self.research = old
            raw = iou_distance(tracks, detections, is_obb=False)
            saved = self.deferrals if kind == 'deferred' else self.reservations
            for i, t in enumerate(tracks):
                if kind in ('bridge', 'bridgecal') and t.id in self.bridges:
                    cost[i] = raw[i]
                    continue
                if kind in ('bridge', 'bridgecal'):
                    continue
                for j, d in enumerate(detections):
                    if int(d.det_ind) in saved.get(t.id, set()):
                        cost[i, j] = raw[i, j]
            return cost
        parameters = mode.removeprefix('cross_').split('_')
        power = float(parameters[-1])
        calibrated = 'cal' in parameters or 'innovation' in parameters or 'residual' in parameters
        mutual = 'mutual' in parameters
        confidence_weighted = 'conf' in parameters
        complementary = 'complement' in parameters
        episode = 'episode' in parameters
        qualified = 'qualified' in parameters
        old = self.research
        base = 'cal_innovation_3' if 'innovation' in parameters else 'cal_ratio_3'
        if 'residual' in parameters:
            base = 'cal_residual_3'
        self.research = replace(old, high=base if calibrated else 'confirmed_lost')
        try:
            parent = CalibratedSupportTracker if calibrated else TemporalIoUTracker
            reference = parent._association_cost(self, tracks, detections, stage)
        finally:
            self.research = old
        if not len(self.low_boxes):
            return reference
        boxes = np.asarray([d.xyxy for d in detections])
        predicted = np.asarray([t.xyxy for t in tracks])
        low_current = iou_components(predicted, self.low_boxes)[4]
        active = np.asarray([t.state == TrackState.Tracked for t in tracks])
        if mutual:
            evidence = [tube_components(t.xyxy, np.concatenate((boxes, self.low_boxes)),
                        self.anchors.get(t.id, []), self.frame_count) for t in tracks]
            low_evidence = np.asarray([e[0][len(boxes):] for e in evidence])
            feasible_pairs = mutual_low_support(low_current, low_evidence, active)
        for i, t in enumerate(tracks):
            if t.state != TrackState.Tracked:
                continue
            feasible = feasible_pairs[i] if mutual else low_current[i] >= .5
            if not feasible.any():
                continue
            history = self.anchors.get(t.id, [])
            temporal, _, reliability = evidence[i] if mutual else tube_components(
                t.xyxy, np.concatenate((boxes, self.low_boxes)), history, self.frame_count)
            if reliability == 0:
                continue
            high_temporal, low_temporal = temporal[:len(boxes)], temporal[len(boxes):]
            continuing = episode and t.id in self.bridges
            if qualified:
                feasible &= qualified_low_support(low_current[i], low_temporal, continuing)
                if not feasible.any():
                    continue
            high_temporal = stage_evidence(high_temporal, np.asarray([d.conf for d in detections]),
                                          confidence_weighted, continuing)
            low_temporal = stage_evidence(low_temporal, self.low_confidences,
                                         confidence_weighted, continuing)
            if complementary:
                high_temporal = complementary_evidence(high_temporal, np.asarray([d.conf for d in detections]))
                low_temporal = complementary_evidence(low_temporal, self.low_confidences)
            alternative = low_temporal[feasible].max()
            original = reference[i].copy()
            reference[i] = 1-relative_overlap(1-reference[i], high_temporal, alternative, power)
            selected = feasible & (low_temporal >= alternative)
            self.reservations[t.id] = set(self.low_indices[selected].tolist())
            if np.any((original <= self.match_thresh) & (reference[i] > self.match_thresh)):
                self.deferrals[t.id] = self.reservations[t.id]
                self.bridges.add(t.id)
        return reference
