"""The new paper name keeps existing installations and stream behavior intact."""
import subprocess
import sys

import numpy as np

import chart
import nahctrack


def test_namespaces_share_tracker_and_configuration():
    assert nahctrack.NAHCTrack is chart.CHART is chart.NAHCTrack
    assert nahctrack.ByteTrack is chart.ByteTrack
    assert nahctrack.TrackerConfig is chart.TrackerConfig
    assert nahctrack.__version__ == chart.__version__ == "0.4.1"


def test_new_and_legacy_module_commands_produce_identical_tracks(tmp_path):
    detections = tmp_path / "detections.csv"
    detections.write_text(
        "frame,x1,y1,x2,y2,score,class_id\n"
        "1,10,20,40,80,0.9,0\n"
        "2,11,20,41,80,0.3,0\n"
        "4,13,20,43,80,0.9,0\n", encoding="utf-8")
    outputs = []
    for namespace, method in (("nahctrack", "nahctrack"), ("chart", "chart")):
        output = tmp_path / f"{namespace}.txt"
        subprocess.run([
            sys.executable, "-m", namespace, "track",
            "--detections", str(detections), "--output", str(output),
            "--height", "100", "--width", "200", "--num-frames", "5",
            "--method", method,
        ], check=True, capture_output=True, text=True)
        outputs.append(output.read_text(encoding="utf-8"))
    assert outputs[0] == outputs[1]
    rows = np.loadtxt(tmp_path / "nahctrack.txt", delimiter=",")
    np.testing.assert_array_equal(rows[:, 0], [1, 2, 4])
    np.testing.assert_array_equal(rows[:, 1], [1, 1, 1])


def test_new_namespace_demo_renders_current_name(tmp_path):
    subprocess.run([
        sys.executable, "-m", "nahctrack", "demo", "--output", str(tmp_path),
    ], check=True, capture_output=True, text=True)
    preview = (tmp_path / "trajectories.svg").read_text(encoding="utf-8")
    assert "NAHCTrack: synthetic trajectory demo" in preview
    assert (tmp_path / "tracks.txt").stat().st_size > 0
