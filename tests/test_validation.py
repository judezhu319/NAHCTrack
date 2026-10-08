"""Invalid input must fail before frame/identity state is modified."""
import numpy as np
import pytest

from chart import ByteTrack, CHART, TrackerConfig


VALID = np.array([[10., 10., 40., 80., .9, 0.]])


@pytest.mark.parametrize("factory", [CHART, ByteTrack])
@pytest.mark.parametrize("invalid", [
    None, [1, 2, 3, 4, .9, 0], np.empty((0, 5)), np.ones((1, 7)),
    [[10, 10, 10, 80, .9, 0]], [[10, 10, 40, 5, .9, 0]],
    [[10, 10, 40, 80, 1.1, 0]], [[10, 10, 40, 80, -.1, 0]],
    [[10, 10, 40, 80, .9, -.1]], [[10, 10, 40, 80, .9, .5]],
    [[10, 10, np.nan, 80, .9, 0]], [[10, 10, np.inf, 80, .9, 0]],
    [["10", "10", "40", "80", ".9", "0"]],
    [[10, 10], [10, 10, 40, 80, .9, 0]],
])
def test_malformed_detections_do_not_advance_state(factory, invalid):
    tracker = factory()
    with pytest.raises(ValueError):
        tracker.update(invalid, (100, 200))
    assert tracker.frame_id == 0
    assert tracker.update(VALID, (100, 200))[0, 4] == 1


@pytest.mark.parametrize("invalid", [(0, 100), (100, -1), (100, 50.5),
                                      (100,), (100, 100, 3), (True, 100), None,
                                      (100, np.inf), (np.nan, 100)])
def test_invalid_image_dimensions_do_not_advance_state(invalid):
    tracker = CHART()
    with pytest.raises(ValueError):
        tracker.update(VALID, invalid)
    assert tracker.frame_id == 0
    assert tracker.update(VALID, (100, 200))[0, 4] == 1


@pytest.mark.parametrize("fps", [0, -1, np.inf, np.nan, True, "30", None])
def test_invalid_frame_rates(fps):
    with pytest.raises(ValueError):
        CHART(frame_rate=fps)


def test_configuration_validation_and_integer_inputs():
    with pytest.raises(TypeError):
        CHART(config={"cian": False})
    with pytest.raises(TypeError):
        TrackerConfig(cian=1)
    with pytest.raises(ValueError):
        TrackerConfig.from_ablation("ACB")
    result = CHART().update([[10, 10, 40, 80, 1, 0]], (100, 200))
    assert result.shape == (1, 8)


def test_validation_failure_during_active_stream_leaves_predictions_unchanged():
    tracker, control = CHART(), CHART()
    tracker.update(VALID, (100, 200))
    control.update(VALID, (100, 200))
    with pytest.raises(ValueError):
        tracker.update([[0, 0, 0, 1, .9, 0]], (100, 200))
    assert tracker.frame_id == 1
    np.testing.assert_array_equal(tracker.update(VALID, (100, 200)),
                                  control.update(VALID, (100, 200)))
