"""A minimal two-frame integration. Replace boxes with your detector output."""
import numpy as np

from nahctrack import NAHCTrack


def main():
    tracker = NAHCTrack(frame_rate=30)
    frames = [
        np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32),
        np.array([[124, 80, 204, 160, 0.90, 0]], dtype=np.float32),
        np.empty((0, 6), dtype=np.float32),
    ]
    for frame_id, detections in enumerate(frames, start=1):
        tracks = tracker.update(detections, image_shape=(540, 960))
        print(f"Frame {frame_id}: {tracks}")
    tracker.reset()


if __name__ == "__main__":
    main()
