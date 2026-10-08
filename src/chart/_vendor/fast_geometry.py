"""Vectorized equivalents of the historical-overlap kernels."""
import numpy as np
from collections import deque
from chart._vendor import temporal_iou as original
_FRAME_MODELS = {}


def model_for(history, frame):
    if not isinstance(history, deque):
        return original.anchor_model(history, frame)
    key = (id(history), frame)
    if key not in _FRAME_MODELS:
        _FRAME_MODELS[key] = original.anchor_model(history, frame)
    return _FRAME_MODELS[key]


def transported_areas(detections, model, frame):
    time, boxes, weights, velocity, reliability, forecast = model
    d = np.asarray(detections, float).reshape(-1, 4)
    dt = frame-time
    center = ((d[:, :2]+d[:, 2:])/2)[None]-dt[:, None, None]*velocity[:2]
    size = (d[:, 2:]-d[:, :2])[None]*np.exp(
        np.clip(-dt[:, None, None]*velocity[2:], -np.log(2), np.log(2)))
    left, right = center-size/2, center+size/2
    overlap = np.maximum(np.minimum(boxes[:, None, 2:], right)
                         - np.maximum(boxes[:, None, :2], left), 0)
    intersection = overlap.prod(axis=2)
    a = np.maximum(boxes[:, 2:]-boxes[:, :2], 1e-9).prod(axis=1)[:, None]
    b = np.maximum(right-left, 1e-9).prod(axis=2)
    return intersection, a+b-intersection


def tube_components(predicted, detections, history, frame):
    model = model_for(history, frame)
    p = np.asarray(predicted, float).reshape(1, 4)
    d = np.asarray(detections, float).reshape(-1, 4)
    if model is None:
        ordinary = original.iou_components(p, d)[4][0]
        return ordinary, ordinary, 0.
    weights = model[2]/model[2].sum()
    intersection, union = transported_areas(d, model, frame)
    temporal = (weights[:, None]*intersection).sum(axis=0)/np.maximum(
        (weights[:, None]*union).sum(axis=0), 1e-12)
    fitted = original.iou_components(model[5][None], d)[4][0]
    return temporal, fitted, model[4]


def history_overlap_bounds(detections, history, frame):
    model = model_for(history, frame)
    d = np.asarray(detections, float).reshape(-1, 4)
    if model is None:
        return np.zeros(len(d)), np.ones(len(d))
    intersection, union = transported_areas(d, model, frame)
    overlaps = intersection/np.maximum(union, 1e-9)
    return overlaps.min(axis=0), overlaps.max(axis=0)


def install():
    from chart._vendor import coupled_iou
    from chart._vendor import temporal_calibration
    from chart._vendor import cross_stage_overlap
    update = cross_stage_overlap.CrossStageOverlapTracker._update_impl

    def update_with_frame_cache(self, *args, **kwargs):
        _FRAME_MODELS.clear()
        return update(self, *args, **kwargs)

    cross_stage_overlap.CrossStageOverlapTracker._update_impl = update_with_frame_cache
    for module in (original, coupled_iou, temporal_calibration, cross_stage_overlap):
        if hasattr(module, 'tube_components'):
            module.tube_components = tube_components
        if hasattr(module, 'history_overlap_bounds'):
            module.history_overlap_bounds = history_overlap_bounds
