"""Deterministic algorithm parity, lifecycle, and stream-isolation checks."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

from chart import ByteTrack, CHART, TrackerConfig


def reference_frames():
    """Synthetic crossings, weak detections, gaps, and unconfirmed objects."""
    for frame in range(1, 181):
        rows = []
        if frame not in (22, 23, 60) and not 100 <= frame < 135:
            x, y = 40 + 2.1 * frame, 50 + .12 * frame
            rows.append([x, y, x + 46, y + 54, .30 if frame % 11 in (0, 1) else .88, 0])
        if 3 <= frame <= 160 and frame not in (75, 76, 77):
            x = 510 - 1.8 * frame
            rows.append([x, 58, x + 57, 148, .9 if frame % 9 else .2, 0])
        if 85 <= frame <= 152:
            rows.append([60, 210 + .3 * frame, 130, 305 + .3 * frame, .73, 0])
        if frame % 17 == 0:
            rows.append([400, 300, 455, 360, .09, 0])
        if frame in (50, 110):
            rows.append([710, 320, 765, 395, .82, 0])
        if frame in (65, 66):
            rows = []
        yield np.asarray(rows, dtype=float).reshape(-1, 6)


def box(score=.9, x=100., cls=0):
    return np.array([[x, 80., x + 60., 170., score, cls]], dtype=float)


@pytest.fixture(scope="module")
def reference():
    path = Path(__file__).parent / "fixtures" / "sensors_reference_2880_frames.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("fps", [30, 15])
@pytest.mark.parametrize("cell", ["baseline", "A", "B", "C", "AB", "AC", "BC", "ABC"])
def test_exact_experiment_reference_for_2880_updates(reference, fps, cell):
    expected_frames = reference[f"{cell}_{fps}"]
    assert len(expected_frames) == 180
    config = TrackerConfig.from_ablation(cell)
    assert config.ablation == cell
    tracker = CHART(frame_rate=fps, config=config)
    for frame, (dets, expected) in enumerate(zip(reference_frames(), expected_frames), 1):
        actual = tracker.update(dets, image_shape=(540, 960))
        np.testing.assert_array_equal(actual, np.asarray(expected).reshape(-1, 8),
                                      err_msg=f"{cell} at {fps} fps, frame {frame}")
        assert tracker.frame_id == frame


@pytest.mark.parametrize("factory", [CHART, ByteTrack])
def test_original_coordinates_class_and_detection_index(factory):
    tracker = factory()
    dets = np.vstack([box(.09, x=300.), box(cls=2)])
    original = dets.copy()
    rows = tracker.update(dets, image_shape=(1080, 1920))
    np.testing.assert_array_equal(dets, original)
    np.testing.assert_array_equal(rows[0, :4], [100., 80., 160., 170.])
    assert rows[0, 4] == 1
    assert rows[0, 6] == 2
    assert rows[0, 7] == 1
    assert tracker.parameters["track_thresh"] == .65
    assert tracker.parameters["track_buffer"] == 25


@pytest.mark.parametrize("factory", [CHART, ByteTrack])
def test_low_score_continuation_gap_reactivation_and_expiry(factory):
    tracker = factory(frame_rate=30)
    first_id = tracker.update(box(), (540, 960))[0, 4]
    assert tracker.update(box(.3), (540, 960))[0, 4] == first_id
    if factory is CHART:
        assert tracker.stage_counts["second_matches"] == 1
    assert tracker.update([], (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960))[0, 4] == first_id
    if factory is CHART:
        assert tracker.stage_counts["reactivations"] == 1
    for _ in range(28):
        assert tracker.update([], (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960))[0, 4] != first_id


@pytest.mark.parametrize("factory", [CHART, ByteTrack])
def test_low_scores_do_not_initialize_and_unconfirmed_track_is_removed(factory):
    tracker = factory()
    for score in (.3, .09, .1, .45, .55, .65):
        assert tracker.update(box(score), (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960)).shape == (0, 8)
    assert tracker.update([], (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960)).shape == (0, 8)
    assert tracker.update(box(), (540, 960))[0, 4] == 2


def test_reset_and_interleaved_streams_have_independent_ids():
    trackers = [CHART(), ByteTrack(), CHART(config=TrackerConfig.from_ablation("AB"))]
    for tracker in trackers:
        assert tracker.update(box(), (540, 960))[0, 4] == 1
    dets = np.vstack([box(), box(x=500.)])
    for tracker in trackers:
        tracker.update(dets, (540, 960))
    for tracker in trackers:
        np.testing.assert_array_equal(tracker.update(dets, (540, 960))[:, 4], [1, 2])
        tracker.reset()
        assert tracker.frame_id == 0
        assert tracker.update(box(), (540, 960))[0, 4] == 1


def test_parallel_instances_preserve_reference(reference):
    def run(factory):
        tracker = factory()
        return [tracker.update(dets, (540, 960)) for dets in reference_frames()]

    factories = [CHART, ByteTrack, CHART, ByteTrack]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, factories))
    for factory, frames in zip(factories, results):
        expected = reference["ABC_30" if factory is CHART else "baseline_30"]
        for actual, wanted in zip(frames, expected):
            np.testing.assert_array_equal(actual, np.asarray(wanted).reshape(-1, 8))


def test_paper_parameters_and_no_size_specific_damping():
    from chart._vendor.amem.noise import apply_small_target, q_scale_from_consistency

    tracker = CHART()
    cfg = tracker._backend.noise_cfg
    assert (cfg.beta_R, cfg.r_min, cfg.r_max) == (64., .001, 4.)
    assert (cfg.beta_Q, cfg.q_min, cfg.q_max) == (.5, .125, 10.)
    scales = q_scale_from_consistency(np.array([.01, 1., 100.]), cfg)
    np.testing.assert_array_equal(scales, [.125, 1., 10.])
    for height in (20., 64., 180.):
        np.testing.assert_array_equal(
            apply_small_target(scales.copy(), np.full(3, height), cfg), scales)
    for frame in range(30):
        tracker.update(box(x=100. + frame), (540, 960))
    assert {len(history) for history in tracker._backend.anchors.values()} == {16}
    tracker.reset()
    assert tracker._backend.noise_cfg.small_q_damp == 1.
    assert tracker.parameters["track_thresh"] == .65


def test_paper_reference_equals_neutral_ablation(reference):
    tracker = ByteTrack()
    for dets, expected in zip(reference_frames(), reference["baseline_30"]):
        np.testing.assert_array_equal(tracker.update(dets, (540, 960)),
                                      np.asarray(expected).reshape(-1, 8))
