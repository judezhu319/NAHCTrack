"""Forecast the self-overlap scale from strictly past association geometry."""
from dataclasses import replace
import numpy as np

from chart._vendor.cross_stage_overlap import CrossStageOverlapTracker
from chart._vendor.fast_geometry import tube_components


def timed_reference_samples(history, count=3):
    history = list(history)
    samples = []
    for end in range(max(4, len(history)-count), len(history)):
        frame, box, _ = history[end]
        temporal, _, reliability = tube_components(box, box[None], history[:end], frame)
        if reliability > 0:
            samples.append((frame, float(temporal[0])))
    return np.asarray(samples, float).reshape(-1, 2)


def overlap_trend(samples):
    """Use a median pairwise slope in log-overlap coordinates."""
    if not len(samples):
        return 0., 0., 0.
    time, overlap = np.asarray(samples).T
    if np.any(overlap <= np.finfo(float).eps):
        return float(time[-1]), float(np.log(max(np.median(overlap), np.finfo(float).eps))), 0.
    log_overlap = np.log(overlap)
    if len(samples) < 3:
        return float(time[-1]), float(np.log(np.median(overlap))), 0.
    origin = time[-1]
    time = time-origin
    slopes = [(log_overlap[j]-log_overlap[i])/(time[j]-time[i])
              for i in range(len(time)) for j in range(i+1, len(time))]
    slope = float(np.median(slopes))
    intercept = float(np.median(log_overlap-slope*time))
    return float(origin), intercept, slope


def forecast_overlap(trend, frame):
    origin, intercept, slope = trend
    return float(np.exp(np.clip(intercept+slope*(frame-origin), -36., 0.)))


class HorizonCalibrationTracker(CrossStageOverlapTracker):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.overlap_trends = {}
        self.horizon_active = False

    def _reference(self, track_id, count):
        if not self.horizon_active:
            return super()._reference(track_id, count)
        history = self.anchors.get(track_id, [])
        stamp = history[-1][0] if history else -1
        key = (track_id, count)
        cached = self.overlap_trends.get(key)
        if cached is None or cached[0] != stamp:
            cached = (stamp, overlap_trend(timed_reference_samples(history, count)))
            self.overlap_trends[key] = cached
        return forecast_overlap(cached[1], self.frame_count)

    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if not mode.startswith('horizon_'):
            return super()._association_cost(tracks, detections, stage)
        original = self.research
        previous_active = self.horizon_active
        mapped = mode.replace('horizon_', 'cal_', 1)
        self.research = replace(original, **{'high' if stage == 'first' else 'low': mapped})
        self.horizon_active = True
        try:
            return super()._association_cost(tracks, detections, stage)
        finally:
            self.research = original
            self.horizon_active = previous_active
