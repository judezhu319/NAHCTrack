"""The paper's RoundaboutHD evaluation-only parking/annotation ignore protocol."""
from collections import Counter

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

from _trackeval.metrics import CLEAR, HOTA, Identity

METRICS = ("HOTA", "AssA", "MOTA", "IDF1", "IDSW")


def overlap(a, b, *, ioa=False):
    """Pairwise xywh IoU, or intersection over the first box's area."""
    a, b = np.asarray(a).reshape(-1, 4), np.asarray(b).reshape(-1, 4)
    lo = np.maximum(a[:, None, :2], b[None, :, :2])
    hi = np.minimum(a[:, None, :2] + a[:, None, 2:], b[None, :, :2] + b[None, :, 2:])
    intersection = np.maximum(0, hi - lo).prod(axis=2)
    area_a, area_b = a[:, 2:].prod(axis=1), b[:, 2:].prod(axis=1)
    denominator = area_a[:, None] if ioa else area_a[:, None] + area_b[None, :] - intersection
    return intersection / np.maximum(denominator, 1e-12)


def prepare(gt, predictions, frames, polygons):
    """Protect valid-GT matches before ignoring unmatched parking/conflict boxes.

    This runs after tracking, preserves input row order, and never filters the
    detector input. The same prepared observations feed all three metrics.
    """
    polygons = [np.asarray(p, dtype=np.float32) for p in polygons]
    gt_frames, prediction_frames, similarities = [], [], []
    audit = Counter()
    for frame in range(1, frames + 1):
        g, p = gt[gt[:, 0] == frame], predictions[predictions[:, 0] == frame]
        if len(np.unique(p[:, 1])) != len(p):
            raise ValueError(f"Repeated prediction IDs in frame {frame}")
        counts = Counter(g[:, 1].astype(int))
        conflict_ids = [key for key, count in counts.items() if count > 1]
        conflict = np.isin(g[:, 1].astype(int), conflict_ids)
        ignored_gt, valid_gt = g[conflict], g[~conflict]
        sim = overlap(valid_gt[:, 2:6], p[:, 2:6])
        protected = np.zeros(len(p), dtype=bool)
        if len(valid_gt) and len(p):
            gi, pi = linear_sum_assignment(-np.where(sim >= 0.5, sim + 1000, 0))
            protected[pi[sim[gi, pi] >= 0.5]] = True
        conflict_candidate = np.zeros(len(p), dtype=bool)
        if len(ignored_gt) and len(p):
            conflict_candidate = overlap(p[:, 2:6], ignored_gt[:, 2:6], ioa=True).max(axis=1) > 0.5
        parking_candidate = np.zeros(len(p), dtype=bool)
        for index, row in enumerate(p):
            center = (float(row[2] + row[4] / 2), float(row[3] + row[5] / 2))
            parking_candidate[index] = any(cv2.pointPolygonTest(poly, center, False) >= 0 for poly in polygons)
        removed = (conflict_candidate | parking_candidate) & ~protected
        audit.update(raw_gt_observations=len(g), valid_gt_observations=len(valid_gt),
                     conflicting_frame_id_pairs=len(conflict_ids), ignored_gt_observations=len(ignored_gt),
                     raw_track_observations=len(p), valid_track_observations=int((~removed).sum()),
                     ignored_track_observations=int(removed.sum()),
                     protected_track_observations=int(protected.sum()))
        gt_frames.append(valid_gt)
        prediction_frames.append(p[~removed])
        similarities.append(sim[:, ~removed])
    gt_ids = sorted({int(value) for rows in gt_frames for value in rows[:, 1]})
    prediction_ids = sorted({int(value) for rows in prediction_frames for value in rows[:, 1]})
    gm, pm = {tid: i for i, tid in enumerate(gt_ids)}, {tid: i for i, tid in enumerate(prediction_ids)}
    return {
        "num_timesteps": frames, "num_gt_ids": len(gm), "num_tracker_ids": len(pm),
        "num_gt_dets": sum(map(len, gt_frames)), "num_tracker_dets": sum(map(len, prediction_frames)),
        "gt_ids": [np.array([gm[int(v)] for v in rows[:, 1]], dtype=int) for rows in gt_frames],
        "tracker_ids": [np.array([pm[int(v)] for v in rows[:, 1]], dtype=int) for rows in prediction_frames],
        "similarity_scores": similarities,
    }, dict(audit)


def evaluate(gt, predictions, frames, polygons):
    data, audit = prepare(gt, predictions, frames, polygons)
    hota = HOTA().eval_sequence(data)
    clear = CLEAR({"THRESHOLD": 0.5, "PRINT_CONFIG": False}).eval_sequence(data)
    identity = Identity({"THRESHOLD": 0.5, "PRINT_CONFIG": False}).eval_sequence(data)
    return {
        "HOTA": 100 * float(np.mean(hota["HOTA"])),
        "AssA": 100 * float(np.mean(hota["AssA"])),
        "MOTA": 100 * float(clear["MOTA"]),
        "IDF1": 100 * float(identity["IDF1"]),
        "IDSW": int(clear["IDSW"]),
    }, audit


def aggregate(rows):
    """Four-camera equal-weight ratio means; ID switches are summed."""
    return {key: int(sum(row[key] for row in rows)) if key == "IDSW"
            else float(np.mean([row[key] for row in rows])) for key in METRICS}
