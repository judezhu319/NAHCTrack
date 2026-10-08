"""Fixed-area support IoU with conservative observation-set assignment."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from chart._vendor.residual_support import (TrustedObservationTracker, DifferentiatedByteTrack,
                              linear_assignment, protected_recovery)
from chart._vendor.interval_support_tracker import area, pair_intersection
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState


def fixed_area_iou(p, q, d):
    """Maximum IoU over K subset X subset E with |X|=|P|.

    K=P intersect Q and E=P union Q. The area constraint prevents a tiny
    detection from claiming a large, uncertain prediction as a perfect match.
    """
    p, q, d = (np.asarray(x, float).reshape(-1, 4) for x in (p, q, d))
    k = np.c_[np.maximum(p[:, :2], q[:, :2]), np.minimum(p[:, 2:], q[:, 2:])]
    pd, qd, kd = (area(pair_intersection(x, d)) for x in (p, q, k))
    intersection = np.minimum(pd + qd - kd, (area(p)-area(k))[:, None]+kd)
    return intersection / np.maximum(area(p)[:, None]+area(d)[None, :]-intersection, 1e-12)


def bounded_reference(history, frame, predicted):
    """Translate the last measured shape, with reliability-limited travel.

    Vehicle extent is taken from the latest actual observation. Extrapolation
    time beyond the observed history span contributes no additional travel.
    """
    if history is None or len(history) < 3:
        return np.asarray(predicted)
    times = np.array([t for t, _ in history], float)
    boxes = np.array([b for _, b in history], float)
    velocity = np.diff(boxes[:, :2], axis=0)/np.diff(times)[:, None]
    v = np.median(velocity, axis=0)
    scatter = np.median(np.linalg.norm(velocity-v, axis=1))
    speed = np.linalg.norm(v)
    reliability = speed/(speed+scatter) if speed+scatter > 0 else 1.
    reliability *= (len(history)-2)/(len(history)-1)
    gap = frame-times[-1]
    span = times[-1]-times[0]
    reliability *= min(1., span/gap)
    size = np.array([boxes[-1, 2]*boxes[-1, 3], boxes[-1, 3]])
    center = boxes[-1, :2]+min(gap, span)*v
    measured = np.r_[center-size/2, center+size/2]
    return predicted+reliability*(measured-predicted)


def conserve_observations(reference, proposal, threshold):
    """Reassign only vertices already selected by the reference assignment."""
    matches, _, _ = linear_assignment(reference, thresh=threshold)
    if len(matches) < 2:
        return reference
    rows, cols = matches[:, 0], matches[:, 1]
    ix = np.ix_(rows, cols)
    admissible = reference[ix] <= threshold
    cost = np.where(admissible, proposal[ix], 1e6)
    r, c = linear_sum_assignment(cost)
    result = np.ones_like(reference)
    result[rows[r], cols[c]] = proposal[rows[r], cols[c]]
    return result


class MassSupportTracker(TrustedObservationTracker):
    def _association_cost(self, tracks, detections, stage):
        if stage != 'first' or not tracks or not detections or self.research.high == 'iou':
            return DifferentiatedByteTrack._association_cost(self, tracks, detections, stage)
        reference = fuse_score(iou_distance(tracks, detections, is_obb=False), detections)
        p = np.array([t.xyxy for t in tracks])
        q = np.array([bounded_reference(self.trusted_observations.get(t.id),
                                       self.frame_count, t.xyxy) for t in tracks])
        proposed = fuse_score(1-fixed_area_iou(p, q, [d.xyxy for d in detections]), detections)
        if self.research.high == 'mass_lost':
            eligible = np.broadcast_to(np.array([t.state == TrackState.Lost for t in tracks])[:, None],
                                       reference.shape)
            return protected_recovery(reference, proposed, self.match_thresh, eligible)[0]
        if self.research.high == 'mass_balanced':
            return conserve_observations(reference, proposed, self.match_thresh)
        if self.research.high == 'mass_residual':
            return protected_recovery(reference, proposed, self.match_thresh,
                                      np.ones(reference.shape, bool))[0]
        if self.research.high == 'mass':
            return proposed
        raise ValueError(self.research.high)
