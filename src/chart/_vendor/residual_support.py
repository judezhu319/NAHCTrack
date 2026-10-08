"""High-stage set-IoU recovery with an unchanged primary assignment."""
import sys
from pathlib import Path
import numpy as np

from chart._vendor.trusted_observation_tracker import TrustedObservationTracker, trusted_forecast
from chart._vendor.interval_support_tracker import interval_jaccard
from chart._vendor.differentiated_tracker import DifferentiatedByteTrack, rival_overlap
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState
from chart._vendor.boxmot.utils.matching import linear_assignment


def protected_recovery(reference, recovery, threshold, eligible):
    """Return costs whose assignment preserves all reference matches.

    Recovery edges are confined to the unmatched bipartite subgraph. Each
    primary pair is isolated from the recovery graph; its original cost stays.
    """
    matched, rows, cols = linear_assignment(reference, thresh=threshold)
    result = np.full(reference.shape, 1., dtype=reference.dtype)
    if len(matched):
        result[matched[:, 0], matched[:, 1]] = reference[matched[:, 0], matched[:, 1]]
    if len(rows) and len(cols):
        ix = np.ix_(rows, cols)
        result[ix] = np.where(eligible[ix], recovery[ix], reference[ix])
    return result, matched, np.asarray(rows, int), np.asarray(cols, int)


class ResidualSupportTracker(TrustedObservationTracker):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.recovery_counts = dict(primary_pairs=0, recovered_pairs=0,
                                    recovered_lost=0, changed_primary=0)

    def _association_cost(self, tracks, detections, stage):
        reference = DifferentiatedByteTrack._association_cost(
            self, tracks, detections, stage) if stage != 'first' or self.research.high == 'iou' else None
        if reference is not None:
            return reference
        from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance
        reference = fuse_score(iou_distance(tracks, detections, is_obb=False), detections)
        if not tracks or not detections:
            return reference
        matched, rows, cols = linear_assignment(reference, thresh=self.match_thresh)
        if not len(rows) or not len(cols):
            return reference
        eligible_rows = np.ones(len(tracks), bool)
        if self.research.high in ('lost', 'exclusive'):
            eligible_rows = np.array([t.state == TrackState.Lost for t in tracks])
        if not np.any(eligible_rows[rows]):
            return reference
        p = np.array([t.xyxy for t in tracks])
        q = p.copy()
        history_ok = np.zeros(len(tracks), bool)
        for i in rows:
            if not eligible_rows[i]:
                continue
            history = self.trusted_observations.get(tracks[i].id)
            if history and len(history) >= 3:
                forecast, reliability = trusted_forecast(history, self.frame_count)
                q[i] += reliability*(forecast-p[i])
                history_ok[i] = reliability > 0
        boxes = [d.xyxy for d in detections]
        upper = interval_jaccard(p, q, boxes)
        scores = np.array([d.conf for d in detections])[None, :]
        proposed = 1-scores*upper
        eligible = np.broadcast_to((eligible_rows & history_ok)[:, None], reference.shape).copy()
        if self.research.high == 'isolated':
            admissible = reference <= self.match_thresh
            eligible &= ~admissible.any(axis=1)[:, None] & ~admissible.any(axis=0)[None, :]
        if self.research.high == 'exclusive':
            # A forecast must beat every competing supported pair on both axes.
            forecast_iou = interval_jaccard(q, q, boxes)
            ix = np.ix_(rows, cols)
            eligible[ix] &= scores[:, cols]*forecast_iou[ix] > rival_overlap((scores*upper)[ix])
        result, primary, rows, cols = protected_recovery(reference, proposed, self.match_thresh, eligible)
        updated, _, _ = linear_assignment(result, thresh=self.match_thresh)
        primary_set = set(map(tuple, primary))
        updated_set = set(map(tuple, updated))
        assert primary_set <= updated_set
        added = updated_set-primary_set
        self.recovery_counts['primary_pairs'] += len(primary)
        self.recovery_counts['recovered_pairs'] += len(added)
        self.recovery_counts['recovered_lost'] += sum(tracks[i].state == TrackState.Lost for i, _ in added)
        return result
