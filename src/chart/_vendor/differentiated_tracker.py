"""Experimental geometry-only stage costs; no learned loss or output changes."""
from dataclasses import dataclass
import numpy as np

from chart._vendor.stagewise_tracker import StagewiseByteTrack, StageConfig, geometric_cost
from chart._vendor.boxmot.utils.matching import fuse_score


@dataclass(frozen=True)
class ResearchConfig:
    cian: bool = True
    high: str = 'competitive'
    low: str = 'visible'


def iou_components(a, b):
    a = np.asarray(a, dtype=float).reshape(-1, 4)
    b = np.asarray(b, dtype=float).reshape(-1, 4)
    wa = np.maximum(a[:, 2:] - a[:, :2], 1e-9)
    wb = np.maximum(b[:, 2:] - b[:, :2], 1e-9)
    overlap = np.maximum(np.minimum(a[:, None, 2:], b[None, :, 2:])
                         - np.maximum(a[:, None, :2], b[None, :, :2]), 0)
    inter = overlap.prod(axis=2)
    area_a, area_b = wa.prod(axis=1)[:, None], wb.prod(axis=1)[None, :]
    iou = inter / np.maximum(area_a + area_b - inter, 1e-9)
    return a, b, wa, wb, iou, inter, area_a, area_b


def competitive_similarity(a, b):
    """Permit a focal geometric correction in proportion to reciprocal margin."""
    iou = 1 - geometric_cost(a, b, 'iou')
    if not iou.size:
        return iou
    focal = 1 - geometric_cost(a, b, 'fgcd')
    row_rival = np.zeros_like(focal)
    col_rival = np.zeros_like(focal)
    if focal.shape[1] > 1:
        top = np.partition(focal, -2, axis=1)[:, -2:]
        row_rival[:] = top[:, 1, None]
        row_rival[np.arange(len(focal)), np.argmax(focal, axis=1)] = top[:, 0]
    if focal.shape[0] > 1:
        top = np.partition(focal, -2, axis=0)[-2:]
        col_rival[:] = top[1]
        col_rival[np.argmax(focal, axis=0), np.arange(focal.shape[1])] = top[0]
    margin = np.clip((focal - np.maximum(row_rival, col_rival))
                     / np.maximum(focal, 1e-9), 0, 1)
    return np.clip(iou + margin * (focal - iou), 0, 1)


def visible_similarity(a, b, confidence, mode='visible'):
    """Low-score partial-box support, conditional on two surviving boundaries.

    This is an asymmetric box hypothesis, not an occlusion/segmentation oracle.
    Equal-size weak detections receive no partial-visibility exemption.
    """
    a, b, wa, wb, iou, inter, area_a, area_b = iou_components(a, b)
    if not iou.size:
        return iou
    rho = np.clip((np.asarray(confidence) - .10) / (.45 - .10), 0, 1)[None, :]
    if mode == 'confidence':
        return iou * rho
    containment = inter / area_b
    ratio = area_b / area_a
    # At least one boundary on each axis must survive a putative truncation.
    edge_x = np.minimum(np.abs(a[:, None, 0] - b[None, :, 0]),
                        np.abs(a[:, None, 2] - b[None, :, 2])) / wa[:, None, 0]
    edge_y = np.minimum(np.abs(a[:, None, 1] - b[None, :, 1]),
                        np.abs(a[:, None, 3] - b[None, :, 3])) / wa[:, None, 1]
    edge = np.clip(1 - 4 * np.maximum(edge_x, edge_y), 0, 1)
    visible = containment * edge * np.clip(2 * (1 - ratio), 0, 1)
    visible *= (ratio >= .25) & (ratio <= 1)
    partial = np.sqrt(iou * containment)
    geometric = iou + visible * (partial - iou)
    reliability = rho + (1 - rho) * visible
    return np.clip(geometric * reliability, 0, 1)


def paired_shape_similarity(a, b, mode='paired_shape'):
    """Conservative high-score hypothesis, with product-only control.

    Uniform perspective scale change has no shape penalty. Disagreement of
    width and height ratios reduces support for anisotropic box deformation.
    This is an experimental cost, not a validated novelty claim.
    """
    a, b, wa, wb, iou, *_ = iou_components(a, b)
    if not iou.size:
        return iou
    focal = 1 - geometric_cost(a, b, 'fgcd')
    support = iou * focal
    if mode == 'product':
        return support
    ratios = wb[None, :, :] / wa[:, None, :]
    coupled = 2 * np.minimum(ratios[:, :, 0], ratios[:, :, 1]) / ratios.sum(axis=2)
    return np.clip(support * coupled, 0, 1)


def temporal_shape_similarity(a, b, missed_frames, use_shape=True, observed_aspects=None):
    """Relax the extra conservative penalty as the last observation ages.

    The existing focal geometric similarity is the fallback, not a new
    motion prediction or an unbounded expansion of either box.
    """
    a, b, wa, wb, iou, *_ = iou_components(a, b)
    if not iou.size:
        return iou
    focal = 1 - geometric_cost(a, b, 'fgcd')
    support = iou
    if use_shape:
        ratios = wb[None, :, :] / wa[:, None, :]
        support = support * (2 * np.minimum(ratios[:,:,0],ratios[:,:,1]) / ratios.sum(axis=2))
    reliability = 1/(1+np.maximum(np.asarray(missed_frames,dtype=float),0))[:,None]
    if observed_aspects is not None:
        predicted_aspect = wa[:,0]/wa[:,1]
        observed_aspect = np.maximum(np.asarray(observed_aspects,dtype=float),1e-9)
        agreement = np.minimum(predicted_aspect,observed_aspect)/np.maximum(predicted_aspect,observed_aspect)
        reliability *= agreement[:,None]
    return np.clip(focal*((1-reliability)+reliability*support),0,1)


def rival_overlap(iou):
    """Best alternative in the same row or column, excluding the pair itself."""
    if not iou.size:
        return np.zeros_like(iou)
    row = np.zeros_like(iou)
    col = np.zeros_like(iou)
    if iou.shape[1] > 1:
        top = np.partition(iou, -2, axis=1)[:, -2:]
        row[:] = top[:, 1, None]
        row[np.arange(len(iou)), np.argmax(iou, axis=1)] = top[:, 0]
    if iou.shape[0] > 1:
        top = np.partition(iou, -2, axis=0)[-2:]
        col[:] = top[1]
        col[np.argmax(iou, axis=0), np.arange(iou.shape[1])] = top[0]
    return np.maximum(row, col)


def exclusive_low_similarity(a, b, confidence):
    """Discount ambiguous low-score pairs; never boost a weak detection."""
    *_, iou, inter, area_a, area_b = iou_components(a, b)
    if not iou.size:
        return iou
    rho = np.clip((np.asarray(confidence) - .10) / (.45 - .10), 0, 1)[None, :]
    rival = rival_overlap(iou)
    exclusive = np.divide(iou, iou + rival, out=np.zeros_like(iou), where=(iou + rival) > 0)
    return iou * rho * exclusive


def winner_preserving_low_similarity(a, b, confidence):
    """Preserve reciprocal winners; discount only dominated low-score pairs."""
    *_, iou, inter, area_a, area_b = iou_components(a, b)
    if not iou.size:
        return iou
    rho = np.clip((np.asarray(confidence) - .10) / (.45 - .10), 0, 1)[None, :]
    rival = rival_overlap(iou)
    support = np.minimum(1, np.divide(iou, rival, out=np.ones_like(iou), where=rival > 0))
    return iou * rho * support


class DifferentiatedByteTrack(StagewiseByteTrack):
    def __init__(self, research=None, **kwargs):
        self.research = research or ResearchConfig()
        super().__init__(stage=StageConfig(self.research.cian, False, False), **kwargs)

    def _association_cost(self, tracks, detections, stage):
        mode = self.research.high if stage == 'first' else self.research.low
        if mode == 'iou' or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        a = np.asarray([t.xyxy for t in tracks])
        b = np.asarray([d.xyxy for d in detections])
        if mode == 'fgcd':
            cost = geometric_cost(a, b, 'fgcd')
        elif stage == 'first' and mode == 'competitive':
            cost = 1 - competitive_similarity(a, b)
        elif stage == 'first' and mode in ('paired_shape', 'product'):
            cost = 1 - paired_shape_similarity(a, b, mode)
        elif stage == 'first' and mode in ('temporal_shape', 'temporal_product'):
            missing = [self.frame_count-t.end_frame-1 for t in tracks]
            cost = 1 - temporal_shape_similarity(a,b,missing,use_shape=mode=='temporal_shape')
        elif stage == 'first' and mode in ('observed_shape', 'observed_product'):
            missing = [self.frame_count-t.end_frame-1 for t in tracks]
            aspects = [t.observations[-1][1][2] for t in tracks]
            cost = 1-temporal_shape_similarity(a,b,missing,use_shape=mode=='observed_shape',
                                               observed_aspects=aspects)
        elif stage == 'second' and mode in ('visible', 'confidence'):
            cost = 1 - visible_similarity(a, b, [d.conf for d in detections], mode)
        elif stage == 'second' and mode == 'exclusive':
            cost = 1 - exclusive_low_similarity(a, b, [d.conf for d in detections])
        elif stage == 'second' and mode == 'winner':
            cost = 1 - winner_preserving_low_similarity(a, b, [d.conf for d in detections])
        elif stage == 'second' and mode == 'disabled':
            cost = np.ones((len(a), len(b)))
        else:
            raise ValueError((stage, mode))
        return fuse_score(cost, detections) if stage == 'first' else cost
