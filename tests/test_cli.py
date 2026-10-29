"""Public replay command checks with small, synthetic CSV inputs."""
import csv

import numpy as np
import pytest

from chart import CHART
from chart import cli


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(cli.FIELDS)
        writer.writerows(rows)
    return path


def test_csv_to_mot_keeps_missing_frames_and_reactivates(tmp_path):
    source = write_csv(tmp_path / "detections.csv", [
        [1, 10, 20, 40, 80, .9, 2],
        [3, 10, 20, 40, 80, .9, 2],
    ])
    target = tmp_path / "nested" / "tracks.txt"
    cli.main(["track", "--detections", str(source), "--output", str(target),
              "--height", "100", "--width", "200", "--num-frames", "5"])
    rows = np.loadtxt(target, delimiter=",")
    assert rows.shape == (2, 10)
    np.testing.assert_array_equal(rows[:, 0], [1, 3])
    np.testing.assert_array_equal(rows[:, 1], [1, 1])
    np.testing.assert_array_equal(rows[:, 2:6], [[10, 20, 30, 60]] * 2)
    np.testing.assert_array_equal(rows[:, 7], [2, 2])


def test_num_frames_advances_trailing_empty_frames(tmp_path, monkeypatch):
    instances = []

    def factory(**kwargs):
        tracker = CHART(**kwargs)
        instances.append(tracker)
        return tracker

    monkeypatch.setattr(cli, "NAHCTrack", factory)
    cli.replay({1: [[10, 20, 40, 80, .9, 0]]}, tmp_path / "tracks.txt",
               num_frames=8, image_shape=(100, 200))
    assert instances[0].frame_id == 8
    cli.replay({}, tmp_path / "empty.txt", num_frames=4)
    assert instances[1].frame_id == 4
    assert (tmp_path / "empty.txt").read_text() == ""


@pytest.mark.parametrize("rows", [
    [[2, 10, 20, 40, 80, .9, 0], [1, 10, 20, 40, 80, .9, 0]],
    [[0, 10, 20, 40, 80, .9, 0]],
    [[1, 10, 20, 10, 80, .9, 0]],
    [[1, 10, 20, 40, 80, 1.2, 0]],
    [[1, 10, 20, 40, 80, .9, .5]],
    [[1, 10, 20, 40, 80, float("nan"), 0]],
    [[1, 10, 20, 40, 80, .9]],
])
def test_invalid_csv_rows_rejected(tmp_path, rows):
    source = write_csv(tmp_path / "invalid.csv", rows)
    with pytest.raises(ValueError):
        cli.load_detections(source)


def test_invalid_header_and_short_num_frames_rejected(tmp_path):
    source = tmp_path / "wrong.csv"
    source.write_text("frame,x1,y1,x2,y2,confidence,class\n", encoding="utf-8")
    with pytest.raises(ValueError, match="CSV header"):
        cli.load_detections(source)
    with pytest.raises(ValueError, match="cover all"):
        cli.replay({3: []}, tmp_path / "output.txt", num_frames=2)
    assert not (tmp_path / "output.txt").exists()
