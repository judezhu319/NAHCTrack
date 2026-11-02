"""Coordinate, class and confidence contracts for CDFF-DETR integration."""
import numpy as np
import pytest

from nahctrack.detector import decode, preprocess


def test_preprocess_rgb_and_scale():
    bgr = np.full((2, 4, 3), [0, 127, 255], dtype=np.uint8)
    tensor = preprocess(bgr)
    assert tensor.shape == (1, 3, 640, 640)
    assert tensor.dtype == np.float32
    assert tensor.flags.c_contiguous
    np.testing.assert_allclose(tensor[0, :, 0, 0], [1, 127 / 255, 0])


def test_decode_original_coordinates_and_dataset_class_selection():
    prediction = np.array([[
        [.5, .5, .2, .4, .8, .1, .05, .02],
        [.2, .3, .1, .2, .1, .9, .04, .01],
        [.5, .5, .2, .2, .1, .01, .02, .03],
    ]], dtype=np.float32)
    all_classes = decode(prediction, (100, 200))
    np.testing.assert_allclose(all_classes, [
        [80, 30, 120, 70, .8, 0], [30, 20, 50, 40, .9, 1],
    ], atol=1e-5)
    np.testing.assert_array_equal(decode(prediction, (100, 200), classes=(0,)), all_classes[:1])
    assert decode(prediction, (100, 200), classes=(3,)).shape == (0, 6)


def test_decode_keeps_overlapping_queries_without_nms():
    prediction = np.array([[[.5, .5, .2, .2, .8, .1, .05, .02]] * 2], dtype=np.float32)
    assert len(decode(prediction, (100, 200))) == 2


@pytest.mark.parametrize("shape", [(0, 10, 3), (10, 10), (10, 10, 4)])
def test_preprocess_rejects_invalid_image_shape(shape):
    with pytest.raises(ValueError, match="BGR"):
        preprocess(np.empty(shape, dtype=np.uint8))
