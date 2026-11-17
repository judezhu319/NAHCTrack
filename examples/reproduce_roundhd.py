"""Reproduce the RoundaboutHD / original CDFF-DETR ByteTrack and NAHCTrack rows.

Run from the repository root after ``pip install -e .``. Cached detections
reproduce tracking and evaluation; ``--mode onnx`` also reruns detection.
"""
import os

# Match the reference single-threaded numerical/tracking execution.
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import argparse
import csv
import json
from pathlib import Path
import time

import cv2
import numpy as np

from nahctrack import ByteTrack, NAHCTrack
from roundhd_evaluation import METRICS, aggregate, evaluate

ROOT = Path(__file__).resolve().parents[1]
CAMERAS = ("cam01", "cam02", "cam03", "cam04")
PAPER_FIRST_FRAME = 901
PAPER_LAST_FRAME = 1800


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def load_rows(path):
    return np.loadtxt(path, delimiter=",", ndmin=2) if path.stat().st_size else np.empty((0, 10))


def expected_metrics():
    with (ROOT / "results/ablation.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["dataset"] == "roundhd" and row["detector"] == "cdff"]
    return {name: {key: int(row[key]) if key == "IDSW" else float(row[key]) for key in METRICS}
            for name, cell in (("ByteTrack", "baseline"), ("NAHCTrack", "ABC"))
            for row in rows if row["cell"] == cell}


def run_sequence(args, sequence, detector, polygons):
    name = sequence["name"]
    if sequence["frames"] < PAPER_LAST_FRAME:
        raise ValueError(f"{name}: the release bundle must contain frames 1–{PAPER_LAST_FRAME}")
    nframes = min(PAPER_LAST_FRAME - PAPER_FIRST_FRAME + 1,
                  args.limit or PAPER_LAST_FRAME)
    destination = args.output / name
    destination.mkdir(parents=True, exist_ok=True)
    tracker_types = {"ByteTrack": ByteTrack, "NAHCTrack": NAHCTrack}
    trackers = {name: cls(frame_rate=sequence["fps"]) for name, cls in tracker_types.items()
                if args.tracker == "both" or args.tracker == name}
    outputs = {name: [] for name in trackers}
    fresh = {}
    capture = None
    current_source_frame = None
    if detector is not None:
        with (args.data / sequence["frame_map"]).open(encoding="utf-8-sig", newline="") as handle:
            mapping = {int(row["frame1_in_split"]): row for row in csv.DictReader(handle)}
        if args.video_dir:
            video_path = args.video_dir / f"{name}.mp4"
            capture = cv2.VideoCapture(str(video_path))
            if not capture.isOpened():
                raise ValueError(f"Cannot open {video_path}")
    cache = np.load(args.data / sequence["detections"]) if detector is None else None
    started = time.perf_counter()
    try:
        for frame in range(1, nframes + 1):
            bundle_frame = PAPER_FIRST_FRAME + frame - 1
            key = f"{bundle_frame:06d}"
            if detector is None:
                detections = cache[key]
            else:
                if capture is not None:
                    source_frame = int(mapping[bundle_frame]["source_video_frame0"])
                    if source_frame != current_source_frame:
                        capture.set(cv2.CAP_PROP_POS_FRAMES, source_frame)
                    ok, image = capture.read()
                    current_source_frame = source_frame + 1
                    if not ok:
                        raise ValueError(f"Cannot read {name}, source frame {source_frame}")
                else:
                    image_path = args.data / mapping[bundle_frame]["image_from_dataset_root"]
                    image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
                if image is None or image.shape[:2] != (sequence["height"], sequence["width"]):
                    raise ValueError(f"Unexpected image dimensions: {name}, frame {frame}")
                detections = detector(image)
                fresh[f"{frame:06d}"] = detections
            for tracker_name, tracker in trackers.items():
                tracks = tracker.update(detections, image_shape=(sequence["height"], sequence["width"]))
                for x1, y1, x2, y2, track_id, score, _, _ in tracks:
                    outputs[tracker_name].append((frame, int(track_id), x1, y1, x2 - x1, y2 - y1, score, 0, -1, -1))
            if frame % 300 == 0 or frame == nframes:
                print(f"{name}: {frame}/{nframes} frames ({time.perf_counter() - started:.1f} s)", flush=True)
    finally:
        if cache is not None:
            cache.close()
        if capture is not None:
            capture.release()
    if fresh:
        np.savez_compressed(destination / "detections.npz", **fresh)
    gt = load_rows(args.data / sequence["gt"])
    gt = gt[(gt[:, 0] >= PAPER_FIRST_FRAME)
            & (gt[:, 0] < PAPER_FIRST_FRAME + nframes)].copy()
    gt[:, 0] -= PAPER_FIRST_FRAME - 1
    results = []
    for tracker_name, rows in outputs.items():
        path = destination / f"{tracker_name}.txt"
        # Preserve the reference MOT serialization before evaluating.
        np.savetxt(path, np.asarray(rows).reshape(-1, 10), delimiter=",",
                   fmt=["%d", "%d", "%.6f", "%.6f", "%.6f", "%.6f", "%.6f", "%d", "%d", "%d"])
        metrics, audit = evaluate(gt, load_rows(path), nframes, polygons[name])
        results.append({"sequence": name, "tracker": tracker_name, "frames": nframes, **metrics})
        save_json(destination / f"{tracker_name}.evaluation.json", {"metrics": metrics, "preprocessing": audit})
    return results


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Extracted roundabout_tracking_subset directory")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("cached", "onnx"), default="cached")
    parser.add_argument("--weights", type=Path, help="Original RoundaboutHD CDFF-DETR ONNX; required for onnx mode")
    parser.add_argument("--provider", default="CPUExecutionProvider")
    parser.add_argument("--threads", type=int, default=1, help="ONNX intra-op CPU threads")
    parser.add_argument("--video-dir", type=Path, help="Optional original cam01.mp4...cam04.mp4; otherwise use bundle JPEGs")
    parser.add_argument("--tracker", choices=("both", "ByteTrack", "NAHCTrack"), default="both")
    parser.add_argument("--sequences", nargs="+", choices=CAMERAS, default=list(CAMERAS))
    parser.add_argument("--limit", type=int, help="First N frames of the selected half for a smoke test")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.mode == "onnx" and args.weights is None:
        parser.error("--weights is required with --mode onnx")
    if args.mode == "cached" and args.video_dir is not None:
        parser.error("--video-dir applies only to --mode onnx")
    return args


def main():
    args = parse_args()
    cv2.setNumThreads(1)
    manifest = json.loads((args.data / "manifest.json").read_text(encoding="utf-8"))
    protocol = json.loads((ROOT / "results/parking_protocol.json").read_text(encoding="utf-8"))
    selected = [sequence for sequence in manifest["sequences"] if sequence["name"] in args.sequences]
    if {sequence["name"] for sequence in selected} != set(args.sequences):
        raise ValueError("Requested sequences are missing from manifest.json")
    detector = None
    if args.mode == "onnx":
        import onnxruntime as ort
        from nahctrack.detector import CDFFDetector
        if args.provider not in ort.get_available_providers():
            raise ValueError(f"Unavailable ONNX provider: {args.provider}; available: {ort.get_available_providers()}")
        detector = CDFFDetector(args.weights, dataset="roundhd", providers=[args.provider], threads=args.threads)
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for sequence in selected:
        rows.extend(run_sequence(args, sequence, detector, protocol["polygons"]))
    with (args.output / "sequence_metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    full = (args.limit is None and set(args.sequences) == set(CAMERAS)
            and all(sequence["frames"] >= PAPER_LAST_FRAME for sequence in selected))
    expected = expected_metrics()
    totals = []
    for name in dict.fromkeys(row["tracker"] for row in rows):
        metrics = aggregate([row for row in rows if row["tracker"] == name])
        total = {"tracker": name, **metrics}
        if full:
            total["expected"] = expected[name]
            total["difference"] = {key: metrics[key] - expected[name][key] for key in METRICS}
            total["matches_paper_rounding"] = all(round(metrics[key], 2) == round(expected[name][key], 2) for key in METRICS)
        totals.append(total)
        print(name + ": " + ", ".join(f"{key}={metrics[key]:.2f}" if key != "IDSW" else f"{key}={metrics[key]}" for key in METRICS))
    save_json(args.output / "summary.json", {"mode": args.mode, "protocol": protocol["name"],
              "complete_paper_subset": full, "sequences": [s["name"] for s in selected],
              "release_frame_range_one_based": [PAPER_FIRST_FRAME, PAPER_LAST_FRAME],
              "source_video_frame_range_zero_based": [8100, 8999],
              "output_frame_numbering": "1-based within the selected half; fresh tracker state",
              "frames_per_sequence": {s["name"]: min(900, args.limit or 900) for s in selected},
              "onnx_providers": detector.session.get_providers() if detector is not None else [],
              "results": totals})
    if not full:
        print("Partial run: metrics describe this prefix/subset, not the paper's complete four-camera table.")
    print(f"Saved {args.output / 'summary.json'}")


if __name__ == "__main__":
    main()
