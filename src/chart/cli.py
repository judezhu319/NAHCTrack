"""Detector-independent replay of CSV detections and a synthetic demo."""
import argparse
import csv
from pathlib import Path

import numpy as np

from . import NAHCTrack, CHART, ByteTrack


FIELDS = ['frame', 'x1', 'y1', 'x2', 'y2', 'score', 'class_id']


def load_detections(path):
    """Read ordered, one-based frame rows; omitted frames have no detections."""
    frames = {}
    previous = 0
    with Path(path).open(newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError('CSV header must be: ' + ','.join(FIELDS))
        for line, row in enumerate(reader, 2):
            try:
                frame = int(row['frame'])
                values = [float(row[k]) for k in FIELDS[1:]]
            except (ValueError, TypeError) as exc:
                raise ValueError(f'Invalid detection on CSV line {line}') from exc
            if frame < 1 or frame < previous:
                raise ValueError(f'Frame numbers must be positive and ordered (line {line})')
            if not np.isfinite(values).all():
                raise ValueError(f'Non-finite detection on CSV line {line}')
            x1, y1, x2, y2, score, cls = values
            if x2 <= x1 or y2 <= y1 or not 0 <= score <= 1 or cls < 0 or cls != int(cls):
                raise ValueError(f'Invalid box, score or class on CSV line {line}')
            frames.setdefault(frame, []).append(values)
            previous = frame
    return frames


def replay(frames, output, *, frame_rate=30, image_shape=(540, 960),
           num_frames=None, method='nahctrack'):
    """Write native posterior boxes in ten-column MOT-style text."""
    final_frame = max(frames, default=0)
    if num_frames is None:
        num_frames = final_frame
    if num_frames < final_frame or num_frames < 1:
        raise ValueError('--num-frames must be positive and cover all CSV frames')
    factory = {'nahctrack': NAHCTrack, 'chart': CHART, 'bytetrack': ByteTrack}[method]
    tracker = factory(frame_rate=frame_rate)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open('w', encoding='utf-8', newline='') as handle:
        for frame in range(1, num_frames + 1):
            dets = np.asarray(frames.get(frame, []), dtype=float).reshape(-1, 6)
            for x1, y1, x2, y2, identity, score, cls, _ in tracker.update(dets, image_shape=image_shape):
                handle.write(f'{frame},{int(identity)},{x1:.6f},{y1:.6f},'
                             f'{x2-x1:.6f},{y2-y1:.6f},{score:.6f},{int(cls)},-1,-1\n')
                count += 1
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(prog='nahctrack', description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    track = sub.add_parser('track', help='Replay precomputed detections without model weights')
    track.add_argument('--detections', type=Path, required=True)
    track.add_argument('--output', type=Path, required=True)
    track.add_argument('--height', type=int, required=True)
    track.add_argument('--width', type=int, required=True)
    track.add_argument('--frame-rate', type=float, default=30)
    track.add_argument('--num-frames', type=int)
    track.add_argument('--method', choices=['nahctrack', 'chart', 'bytetrack'], default='nahctrack')
    demo = sub.add_parser('demo', help='Run an explicitly synthetic tracking illustration')
    demo.add_argument('--output', type=Path, default=Path('runs/demo'))
    demo.add_argument('--gif', action='store_true', help='Also render GIF (install .[demo])')
    args = parser.parse_args(argv)
    try:
        if args.command == 'demo':
            from .demo import run_demo
            run_demo(args.output, make_gif=args.gif)
        else:
            if args.height <= 0 or args.width <= 0 or not np.isfinite(args.frame_rate) or args.frame_rate <= 0:
                parser.error('Image dimensions and frame rate must be positive and finite')
            frames = load_detections(args.detections)
            count = replay(frames, args.output, frame_rate=args.frame_rate,
                           image_shape=(args.height, args.width), num_frames=args.num_frames,
                           method=args.method)
            print(f'Wrote {count} track rows to {args.output}')
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
