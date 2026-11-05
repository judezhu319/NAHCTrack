"""Regression cases for the evaluation-only RoundaboutHD ignore rules."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from roundhd_evaluation import aggregate, evaluate, prepare


def rows(*items):
    return np.asarray([(*item, 1, 0, -1, -1) for item in items], dtype=float).reshape(-1, 10)


def test_valid_gt_protects_a_parking_prediction():
    gt = rows((1, 1, 0, 0, 10, 10))
    pred = rows((1, 9, 0, 0, 10, 10), (1, 10, 20, 0, 10, 10))
    polygons = [[[0, 0], [40, 0], [40, 20], [0, 20]]]
    data, audit = prepare(gt, pred, 1, polygons)
    assert data["num_tracker_dets"] == 1
    assert audit["ignored_track_observations"] == 1
    metrics, _ = evaluate(gt, pred, 1, polygons)
    assert metrics == dict(HOTA=100, AssA=100, MOTA=100, IDF1=100, IDSW=0)


def test_conflicting_annotation_ids_are_ignored_per_frame_only():
    gt = rows((1, 1, 0, 0, 10, 10), (1, 1, 20, 0, 10, 10), (2, 1, 0, 0, 10, 10))
    pred = rows((1, 9, 0, 0, 10, 10), (2, 9, 0, 0, 10, 10))
    data, audit = prepare(gt, pred, 2, [])
    assert data["num_gt_dets"] == data["num_tracker_dets"] == 1
    assert audit["ignored_gt_observations"] == 2
    assert audit["ignored_track_observations"] == 1


def test_aggregate_uses_equal_sequence_means_and_switch_sum():
    result = aggregate([dict(HOTA=10, AssA=20, MOTA=30, IDF1=40, IDSW=2),
                        dict(HOTA=90, AssA=80, MOTA=70, IDF1=60, IDSW=3)])
    assert result == dict(HOTA=50, AssA=50, MOTA=50, IDF1=50, IDSW=5)
