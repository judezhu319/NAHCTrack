"""Run an original CDFF-DETR detector and NAHCTrack on a video."""
import argparse
from pathlib import Path

import cv2

from nahctrack import NAHCTrack
from nahctrack.detector import CDFFDetector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--dataset", choices=("ua", "roundhd"), required=True)
    parser.add_argument("--source", required=True, help="Input video path")
    parser.add_argument("--output", type=Path, default=Path("runs/tracks.txt"))
    parser.add_argument("--frame-rate", type=float, help="Override video metadata FPS")
    parser.add_argument("--provider", default="CPUExecutionProvider",
                        help="ONNX Runtime provider installed on this machine")
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()

    detector = CDFFDetector(args.weights, dataset=args.dataset,
                            providers=[args.provider], threads=args.threads)
    video = cv2.VideoCapture(args.source)
    if not video.isOpened():
        raise RuntimeError(f"Could not open video: {args.source}")
    fps = args.frame_rate or video.get(cv2.CAP_PROP_FPS)
    if not fps > 0:
        video.release()
        raise ValueError("Video has no valid FPS; pass --frame-rate")
    tracker = NAHCTrack(frame_rate=fps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame_id = 0
    try:
        with args.output.open("w", encoding="utf-8") as output:
            while True:
                ok, image = video.read()
                if not ok:
                    break
                frame_id += 1
                tracks = tracker.update(detector(image), image_shape=image.shape[:2])
                for x1, y1, x2, y2, track_id, score, class_id, _ in tracks:
                    output.write(
                        f"{frame_id},{int(track_id)},{x1:.4f},{y1:.4f},"
                        f"{x2-x1:.4f},{y2-y1:.4f},{score:.6f},{int(class_id)},-1,-1\n"
                    )
    finally:
        video.release()
    print(f"Tracked {frame_id} frames; wrote {args.output}")


if __name__ == "__main__":
    main()
