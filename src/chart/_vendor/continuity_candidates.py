"""Identity-continuity candidates with fixed official evaluation."""
import numpy as np
from chart._vendor.gate_calibration import GateBudgetByteTrack, HistorySupportByteTrack, budget_high_penalty
from chart._vendor.differentiated_tracker import DifferentiatedByteTrack, iou_components, rival_overlap
from chart._vendor.stagewise_tracker import geometric_cost
from chart._vendor.boxmot.utils.matching import fuse_score, linear_assignment


def conditional_confidence_similarity(a, b, confidence, occupied=None):
    """Weak confidence discounts dominated pairs, not reciprocal winners."""
    *_, iou, inter, area_a, area_b = iou_components(a, b)
    if not iou.size:
        return iou
    rival = rival_overlap(iou)
    if occupied is not None and len(occupied):
        occupied_iou = iou_components(occupied, b)[4]
        rival = np.maximum(rival, occupied_iou.max(axis=0)[None, :])
    dominance = np.minimum(1, np.divide(iou, rival, out=np.ones_like(iou), where=rival > 0))
    rho = np.clip((np.asarray(confidence)-.10)/(.45-.10), 0, 1)[None, :]
    return iou * (rho + (1-rho)*dominance)


def conditional_partial_similarity(a, b, confidence):
    """Recover aligned partial observations only when pair competition permits."""
    a, b, wa, wb, iou, inter, area_a, area_b = iou_components(a, b)
    if not iou.size:
        return iou
    coverage = inter/area_b
    ratio = area_b/area_a
    edge_x = np.minimum(np.abs(a[:, None, 0]-b[None, :, 0]),
                        np.abs(a[:, None, 2]-b[None, :, 2]))/wa[:, None, 0]
    edge_y = np.minimum(np.abs(a[:, None, 1]-b[None, :, 1]),
                        np.abs(a[:, None, 3]-b[None, :, 3]))/wa[:, None, 1]
    aligned = np.clip(1-4*np.maximum(edge_x, edge_y), 0, 1)
    visible = coverage*aligned*np.clip(2*(1-ratio), 0, 1)*(ratio >= .25)*(ratio <= 1)
    rho = np.clip((np.asarray(confidence)-.10)/(.45-.10), 0, 1)[None, :]
    rival = rival_overlap(iou)
    dominance = np.minimum(1, np.divide(iou, rival, out=np.ones_like(iou), where=rival > 0))
    support = iou+(1-rho)*visible*dominance*(np.sqrt(iou*coverage)-iou)
    return support*(rho+(1-rho)*dominance)


class ConditionalLowMixin:
    low_similarity = staticmethod(conditional_confidence_similarity)

    def _association_cost(self, tracks, detections, stage):
        if stage == 'second' and tracks and detections and self.research.low != 'iou':
            return 1-self.low_similarity(
                np.asarray([t.xyxy for t in tracks]),
                np.asarray([d.xyxy for d in detections]),
                [d.conf for d in detections])
        return super()._association_cost(tracks, detections, stage)


class ConditionalLowGateTracker(ConditionalLowMixin, GateBudgetByteTrack):
    pass


class ConditionalLowFocalTracker(ConditionalLowMixin, DifferentiatedByteTrack):
    pass


class ConditionalLowHistoryTracker(ConditionalLowMixin, HistorySupportByteTrack):
    pass


def directional_support(history, boxes, frame):
    """Observation motion distinguishes competing boxes without changing KF state."""
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    support = np.ones(len(boxes))
    if len(history) < 3:
        return support
    times = np.asarray([entry[0] for entry in history], dtype=float)
    observations = np.asarray([entry[1] for entry in history], dtype=float)
    velocity = np.diff(observations[:, :2], axis=0) / np.diff(times)[:, None]
    median = np.median(velocity, axis=0)
    speed = np.linalg.norm(median)
    if speed == 0:
        return support
    scatter = np.median(np.linalg.norm(velocity-median, axis=1))
    coherence = np.linalg.norm(velocity.sum(axis=0)) / np.linalg.norm(velocity, axis=1).sum()
    displacement = (boxes[:, :2]+boxes[:, 2:])/2-observations[-1, :2]
    distance = np.linalg.norm(displacement, axis=1)
    cosine = np.divide(displacement@median, distance*speed,
                       out=np.ones(len(boxes)), where=distance > 0)
    # Motion over the elapsed interval must exceed measured velocity scatter.
    uncertainty = max(frame-times[-1], 1)*scatter
    reliability = coherence*speed/(speed+scatter)
    strength = reliability*np.divide(distance, distance+uncertainty,
                                    out=np.zeros(len(boxes)), where=distance+uncertainty > 0)
    return np.exp(-strength*(1-np.clip(cosine, -1, 1))/2)


class DirectionalFocalTracker(DifferentiatedByteTrack):
    def _association_cost(self, tracks, detections, stage):
        if stage != 'first' or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        boxes = np.asarray([d.xyxy for d in detections])
        focal = geometric_cost(np.asarray([t.xyxy for t in tracks]), boxes, 'fgcd')
        support = np.asarray([directional_support(t.observations, boxes, self.frame_count)
                              for t in tracks])
        reference = fuse_score(focal, detections)
        proposed = fuse_score(1-(1-focal)*support, detections)
        return budget_high_penalty(reference, proposed, self.match_thresh)


class ConditionalLowDirectionalTracker(ConditionalLowMixin, DirectionalFocalTracker):
    pass


class ConditionalPartialTracker(ConditionalLowMixin, DifferentiatedByteTrack):
    low_similarity = staticmethod(conditional_partial_similarity)


class CrossStageCompetitionMixin:
    def _association_cost(self, tracks, detections, stage):
        if stage == 'first':
            cost = super()._association_cost(tracks, detections, stage)
            matches, _, _ = linear_assignment(cost, thresh=self.match_thresh)
            self.occupied_high_boxes = np.asarray([detections[j].xyxy for _, j in matches]).reshape(-1, 4)
            return cost
        if tracks and detections:
            return 1-conditional_confidence_similarity(
                np.asarray([t.xyxy for t in tracks]),
                np.asarray([d.xyxy for d in detections]),
                [d.conf for d in detections], self.occupied_high_boxes)
        return super()._association_cost(tracks, detections, stage)


class CrossStageFocalTracker(CrossStageCompetitionMixin, DifferentiatedByteTrack):
    pass
