# Integration guide

[README](../README.md) · [Method](method.md) · [Reproducibility](reproducibility.md)

NAHCTrack operates on detections. Image decoding, detector inference, coordinate conversion and rendering belong to the calling application.

The previous `from chart import CHART` and `python -m chart` entry points remain supported and run the same implementation. The distribution name remains `chart-mot`.

## Python API

```python
import numpy as np
from nahctrack import NAHCTrack, ByteTrack

tracker = NAHCTrack(frame_rate=30)
baseline = ByteTrack(frame_rate=30)

detections = np.array([
    [120, 80, 200, 160, 0.92, 0],
    [300, 95, 370, 155, 0.73, 0],
], dtype=np.float32)

tracks = tracker.update(detections, image_shape=(540, 960))
empty_tracks = tracker.update(np.empty((0, 6), dtype=np.float32),
                              image_shape=(540, 960))
tracker.reset()
```

`ByteTrack` exposes the same input/output interface so that the two methods can receive identical detections.

### Input

`detections` is a finite numeric array of shape `(N, 6)`:

| Column | Meaning |
|:--|:--|
| 0–3 | `x1, y1, x2, y2` in original-image pixels |
| 4 | Detection confidence in `[0, 1]` |
| 5 | Non-negative integer class identifier supplied by the detector |

Use positive-width, positive-height boxes. Convert detector outputs from center/width/height, normalized coordinates or network coordinates **before** calling the tracker. Undo letterboxing or direct resizing with the same transform used by the detector.

`image_shape=(height, width)` describes the original image. It does not scale detections. The tracker needs box coordinates and confidence scores, not image pixels or appearance features.

The public tracker associates detections **without separating classes**, consistent with the paper implementation. If the application tracks only cars, filter to the relevant detector class first. Class IDs are detector-specific: `0` in the example is an arbitrary synthetic label, not a universal car identifier.

### Output

The returned numeric array has shape `(M, 8)`:

| Column | Meaning |
|:--|:--|
| 0–3 | Kalman-posterior `x1, y1, x2, y2` in original-image pixels |
| 4 | Track ID |
| 5 | Confidence of the matched detection |
| 6 | Matched detection's class ID |
| 7 | Matched row index in this frame's input detections |

Track IDs, class IDs and detection indices occupy numeric columns in a shared array; cast these fields to integers when formatting output. An empty result has shape `(0, 8)`.

### Frame order and state

Call `update` exactly once per video frame, in time order. A frame without detections still advances the tracker:

```python
tracker.update(np.empty((0, 6), dtype=np.float32), image_shape=(540, 960))
```

The frame rate controls lifecycle timing; it does not resample the input stream. Skipping calls for empty or dropped frames changes the effective motion and lost-track timing.

Only confirmed active tracks are emitted. A detection that starts a new track after the first frame may need confirmation in a following frame. During a gap, the internal state can be predicted while the track is absent from the returned output. Reactivation can restore the previous identity before expiry.

Call `reset()` or create a new tracker for each independent video. Do not interleave cameras through one tracker instance.

Each instance maintains independent track IDs and stream state. An internal update lock serializes the shared geometry calculations and ID-counter access; separate instances do not imply parallel multi-stream tracking throughput.

### Paper configuration and ablations

The public configuration keeps the paper's thresholds fixed: minimum confidence `0.1`, high-score threshold `0.65`, high-score assignment cost gate `0.8` and track-buffer parameter `25`. Frame rate scales the lifecycle buffer as in the underlying ByteTrack implementation. The demonstrated `30` FPS is an example; use the actual source rate.

The frozen implementation uses strict score inequalities: high-score detections have `confidence > 0.65`, and low-score detections have `0.1 < confidence < 0.65`. A score exactly equal to `0.65` belongs to neither stage and is excluded; scores at or below `0.1` are also excluded.

The three paper factors can be enabled independently:

```python
from nahctrack import NAHCTrack, TrackerConfig

tracker = NAHCTrack(frame_rate=25, config=TrackerConfig.from_ablation("AB"))
```

Accepted names are `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` and `ABC`. A is CIAN, B is the complete high-score history recovery stage, and C is low-score history screening. `NAHCTrack()` selects `ABC`. `ByteTrack()` selects the matched baseline. All combinations retain the same thresholds and lifecycle settings. `ByteTrack()` and `NAHCTrack(config=TrackerConfig.from_ablation("baseline"))` run the same neutral configuration. This is the paired ByteTrack configuration in the current manuscript, rather than an assertion that every upstream ByteTrack release uses these defaults.

Version 0.3.0 also uses history capacity 16, four causal self-check samples, competitor support threshold 0.3, process-noise range [0.125, 10], observation-noise range [0.001, 4] and observation exponent 64. Small-target damping is disabled. Upgrading from 0.2.0 changes tracking results even when using the legacy CHART import. The [method note](method.md) explains these settings.

`tracker.frame_id` reports the number of processed frames, including empty frames. `tracker.stage_counts` exposes cumulative matching counters for both NAHCTrack and the neutral ByteTrack configuration. These counters describe processing activity, not evaluated ID switches or accuracy.

## Detection files and MOT-style output

The command-line interface accepts a CSV with this exact header:

```csv
frame,x1,y1,x2,y2,score,class_id
1,120,80,200,160,0.92,0
1,300,95,370,155,0.73,0
2,122,80,202,160,0.90,0
```

Frame numbers are one-based integers. Rows must be ordered by frame; several detections may share a frame. Missing frame numbers are processed as empty frames. To process an empty tail after the last detection, supply the video's total frame count:

```bash
python -m nahctrack track \
  --detections examples/detections.csv \
  --output runs/tracks.txt \
  --height 540 --width 960 \
  --frame-rate 30 --num-frames 180
```

Output has ten comma-separated columns:

```text
frame,track_id,left,top,width,height,score,class_id,-1,-1
```

The box is converted from corner coordinates to top-left plus width/height. The class identifier is preserved in column eight. Some benchmark evaluators require that column to be `-1` or require a particular class mapping; adapt the result to the evaluator's contract instead of treating this output as ground-truth annotations.

Add `--method bytetrack` to run the matched baseline on the same CSV. The default is `--method nahctrack`; `--method chart` is a compatible alias.

## Running the synthetic demo

```bash
python -m nahctrack demo --output runs/demo
```

This creates a small local sequence without a detector or model download. Its detections and output illustrate lifecycle behavior; they do not measure performance on real traffic. The optional GIF needs Pillow:

```bash
python -m pip install -e ".[demo]"
python -m nahctrack demo --output runs/demo --gif
```

## Common integration errors

| Symptom | Check |
|:--|:--|
| Boxes appear at the wrong position | Convert back to original-image coordinates; `image_shape` does not undo detector resizing. |
| No output for a newly visible object | Check detection confidence and track confirmation behavior. |
| Identities change after a long gap | Check whether every frame advances the tracker and whether the track has expired. |
| Different object classes acquire one identity | Filter classes before calling the class-agnostic tracker. |
| A new video inherits old tracks | Reset the tracker at the sequence boundary. |

The [evaluation note](evaluation.md) records the paper's detector and timing protocol. Inference on a different detector is supported, but its accuracy and runtime must be measured separately.
