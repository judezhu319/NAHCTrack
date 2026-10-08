"""Association-only experiment: a set-valued prediction and Jaccard bounds."""
import numpy as np
from chart._vendor.trusted_observation_tracker import TrustedObservationTracker, trusted_forecast
from chart._vendor.boxmot.utils.matching import fuse_score


def area(boxes):
    return np.prod(np.maximum(0., boxes[..., 2:]-boxes[..., :2]), axis=-1)


def pair_intersection(a, b):
    return np.concatenate((np.maximum(a[:, None, :2], b[None, :, :2]),
                           np.minimum(a[:, None, 2:], b[None, :, 2:])), axis=-1)


def interval_jaccard(predicted, reference, detections, lower=False):
    r"""Jaccard bounds for K subset X subset E, K=P&Q, E=P|Q.

    The optional region E\K is included exactly where it overlaps D. Thus
    max_X IoU(X,D) = |D & E| / |D | K|. E is the exact union, not its
    enclosing rectangle. The minimum is |D & K| / |D | E|. These are
    bounds over sets, not predictions of a new bounding box.
    """
    p = np.asarray(predicted, float).reshape(-1, 4)
    q = np.asarray(reference, float).reshape(-1, 4)
    d = np.asarray(detections, float).reshape(-1, 4)
    core = np.concatenate((np.maximum(p[:, :2], q[:, :2]),
                           np.minimum(p[:, 2:], q[:, 2:])), axis=1)
    pd = area(pair_intersection(p, d))
    qd = area(pair_intersection(q, d))
    kd = area(pair_intersection(core, d))
    if lower:
        numerator = kd
        envelope_area = area(p)+area(q)-area(core)
        denominator = area(d)[None, :]+envelope_area[:, None]-(pd+qd-kd)
    else:
        numerator = pd+qd-kd
        denominator = area(d)[None, :]+area(core)[:, None]-kd
    return np.divide(numerator, denominator, out=np.zeros_like(numerator),
                     where=denominator > 0)


class IntervalSupportTracker(TrustedObservationTracker):
    def _association_cost(self, tracks, detections, stage):
        active = self.research.high != 'iou' if stage == 'first' else self.research.low == 'bounds'
        if not active or not tracks or not detections:
            return super()._association_cost(tracks, detections, stage)
        predicted = np.asarray([track.xyxy for track in tracks])
        references = []
        for track in tracks:
            history = self.trusted_observations.get(track.id)
            forecast, reliability = (trusted_forecast(history, self.frame_count)
                                     if history else (track.xyxy, 0.))
            references.append(track.xyxy+reliability*(forecast-track.xyxy))
        similarity = interval_jaccard(predicted, references,
                                      [d.xyxy for d in detections], lower=stage == 'second')
        if stage == 'first' and self.research.high == 'max_reference':
            boxes = [d.xyxy for d in detections]
            similarity = np.maximum(interval_jaccard(predicted, predicted, boxes),
                                    interval_jaccard(references, references, boxes))
        return fuse_score(1-similarity, detections) if stage == 'first' else 1-similarity
