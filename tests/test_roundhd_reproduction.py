"""The current paper evaluates the release bundle's second half from empty state."""
import csv
from pathlib import Path
import sys
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import reproduce_roundhd


@pytest.mark.parametrize("mode", ["cached", "onnx"])
def test_second_half_selection_and_rebased_output(tmp_path, monkeypatch, mode):
    detections = np.array([[0, 0, 10, 10, 0.9, 0]], dtype=np.float32)
    np.savez(tmp_path / "detections.npz", **{"000901": detections, "000902": detections})
    gt = [(900, 99, 0, 0, 10, 10, 1, 0, -1, -1),
          (901, 1, 0, 0, 10, 10, 1, 0, -1, -1),
          (902, 1, 0, 0, 10, 10, 1, 0, -1, -1),
          (903, 1, 0, 0, 10, 10, 1, 0, -1, -1)]
    np.savetxt(tmp_path / "gt.txt", gt, delimiter=",")
    with (tmp_path / "frames.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame1_in_split", "source_video_frame0", "image_from_dataset_root"])
        for bundle_frame, source_frame in [(901, 8100), (902, 8101)]:
            image = np.full((10, 20, 3), bundle_frame - 900, dtype=np.uint8)
            cv2.imwrite(str(tmp_path / f"{bundle_frame}.png"), image)
            writer.writerow([bundle_frame, source_frame, f"{bundle_frame}.png"])

    instances = []

    class Tracker:
        def __init__(self, frame_rate):
            assert frame_rate == 15
            self.calls = 0
            instances.append(self)

        def update(self, values, image_shape):
            np.testing.assert_array_equal(values, detections)
            assert image_shape == (10, 20)
            self.calls += 1
            return np.array([[0, 0, 10, 10, 1, 0.9, 0, 0]])

    observed_frames = []

    def detector(image):
        observed_frames.append(int(image[0, 0, 0]))
        return detections

    monkeypatch.setattr(reproduce_roundhd, "ByteTrack", Tracker)
    monkeypatch.setattr(reproduce_roundhd, "NAHCTrack", Tracker)
    args = SimpleNamespace(data=tmp_path, output=tmp_path / "output", limit=2,
                           tracker="both", video_dir=None)
    sequence = dict(name="cam01", frames=1800, fps=15, width=20, height=10,
                    detections="detections.npz", gt="gt.txt", frame_map="frames.csv")
    rows = reproduce_roundhd.run_sequence(args, sequence, detector if mode == "onnx" else None,
                                          {"cam01": []})
    assert len(instances) == 2
    assert all(tracker.calls == 2 for tracker in instances)
    assert all(row["frames"] == 2 and row["HOTA"] == 100 for row in rows)
    for name in ["ByteTrack", "NAHCTrack"]:
        output = reproduce_roundhd.load_rows(tmp_path / "output" / "cam01" / f"{name}.txt")
        np.testing.assert_array_equal(output[:, 0], [1, 2])
    if mode == "onnx":
        assert observed_frames == [1, 2]
        with np.load(tmp_path / "output/cam01/detections.npz") as cache:
            assert cache.files == ["000001", "000002"]
