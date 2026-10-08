"""Use high-confidence observation history to limit weak-box association drift."""
from collections import deque
import numpy as np
from chart._vendor.gate_calibration import observed_forecast
from chart._vendor.continuity_candidates import (ConditionalLowMixin, CrossStageCompetitionMixin,
                                   conditional_confidence_similarity)
from chart._vendor.differentiated_tracker import DifferentiatedByteTrack
from chart._vendor.stagewise_tracker import geometric_cost
from chart._vendor.boxmot.utils.matching import fuse_score


def trusted_forecast(history, frame):
    times = np.asarray([t for t, p in history], dtype=float)
    boxes = np.asarray([p for t, p in history], dtype=float)
    wh = np.column_stack([boxes[:, 2]*boxes[:, 3], boxes[:, 3]])
    if len(history) < 3:
        predicted, _ = observed_forecast(history, frame)
        return predicted, 0.
    dt = np.diff(times)
    velocity = np.diff(boxes[:, :2], axis=0)/dt[:, None]
    median = np.median(velocity, axis=0)
    center = boxes[-1, :2]+(frame-times[-1])*median
    scale_velocity = np.median(np.diff(np.log(wh), axis=0)/dt[:, None], axis=0)
    size = np.exp(np.log(wh[-1])+(frame-times[-1])*scale_velocity)
    speed = np.linalg.norm(median)
    scatter = np.median(np.linalg.norm(velocity-median, axis=1))
    reliability = speed/(speed+scatter) if speed+scatter > 0 else 1.
    reliability *= (len(history)-2)/(len(history)-1)
    return np.r_[center-size/2, center+size/2], reliability


class TrustedObservationTracker(DifferentiatedByteTrack):
    history_strength = 1.

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.trusted_observations = {}

    def _update_impl(self, dets, img=None, embs=None):
        output = super()._update_impl(dets, img, embs)
        for track in self.active_tracks:
            if track.end_frame == self.frame_count and track.conf > self.track_thresh:
                history = self.trusted_observations.setdefault(track.id, deque(maxlen=8))
                history.append((self.frame_count, track.observations[-1][1].copy()))
        return output

    def _association_cost(self, tracks, detections, stage):
        if stage != 'first' or not tracks or not detections or self.research.high == 'iou':
            return super()._association_cost(tracks, detections, stage)
        boxes = np.asarray([d.xyxy for d in detections])
        predicted = np.asarray([t.xyxy for t in tracks])
        focal = geometric_cost(predicted, boxes, 'fgcd')
        forecasts, reliability = [], []
        for track in tracks:
            history = self.trusted_observations.get(track.id)
            forecast, weight = trusted_forecast(history, self.frame_count) if history else (track.xyxy, 0.)
            forecasts.append(forecast)
            reliability.append(weight)
        trusted = geometric_cost(np.asarray(forecasts), boxes, 'fgcd')
        weight = self.history_strength*np.asarray(reliability)[:, None]
        return fuse_score((1-weight)*focal+weight*trusted, detections)


class TrustedConditionalTracker(ConditionalLowMixin, TrustedObservationTracker):
    pass


class TrustedCrossStageTracker(CrossStageCompetitionMixin, TrustedObservationTracker):
    pass


def history_checked_low_similarity(predicted, forecasts, boxes, confidence, reliability):
    similarity = conditional_confidence_similarity(predicted, boxes, confidence)
    predicted_iou = 1-geometric_cost(predicted, boxes, 'iou')
    trusted_iou = 1-geometric_cost(forecasts, boxes, 'iou')
    agreement = np.divide(trusted_iou, np.maximum(predicted_iou, trusted_iou),
                          out=np.ones_like(trusted_iou),
                          where=np.maximum(predicted_iou, trusted_iou) > 0)
    rho = np.clip((np.asarray(confidence)-.10)/(.45-.10), 0, 1)[None, :]
    weight = np.asarray(reliability)[:, None]*(1-rho)
    return similarity*((1-weight)+weight*agreement)


class HistoryCheckedLowTracker(TrustedObservationTracker):
    def _association_cost(self, tracks, detections, stage):
        if stage != 'second' or not tracks or not detections or self.research.low == 'iou':
            return super()._association_cost(tracks, detections, stage)
        forecasts, reliability = [], []
        for track in tracks:
            history = self.trusted_observations.get(track.id)
            forecast, weight = trusted_forecast(history, self.frame_count) if history else (track.xyxy, 0.)
            forecasts.append(forecast)
            reliability.append(weight)
        return 1-history_checked_low_similarity(
            np.asarray([t.xyxy for t in tracks]), np.asarray(forecasts),
            np.asarray([d.xyxy for d in detections]), [d.conf for d in detections], reliability)
