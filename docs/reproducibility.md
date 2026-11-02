# Reproduction

[README](../README.md) · [Detector guide](detectors.md) · [API](api.md) · [Evaluation protocol](evaluation.md)

The release includes NAHCTrack, a matched ByteTrack baseline, the two unpruned CDFF-DETR detectors, tests and aggregate experiment results. Source videos, dataset annotations and private detection caches are not included. Obtain dataset inputs from their providers under the applicable terms.

## Installation check

Use the tested numerical dependencies for reference regression:

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
python -m nahctrack demo --output runs/demo
```

The synthetic sequence checks the interface and lifecycle; it is not a traffic benchmark.

## Detector input

Use the [released CDFF-DETR detectors](detectors.md), or export detections from another detector:

```csv
frame,x1,y1,x2,y2,score,class_id
1,120,80,200,160,0.92,0
```

Coordinates are in original-image pixels. Keep scores above 0.1 so that ByteTrack's low-confidence stage remains available. Record the detector, weights, class mapping, preprocessing, input resolution and frame range. Input rows must be ordered by frame. Missing frames are processed as empty; use `--num-frames` to include an empty tail.

## Paired experiments

Run NAHCTrack and ByteTrack on identical detection arrays with a fresh instance per video and the actual source frame rate. Use the same sequence range, target classes, ignore regions, matching thresholds and metric aggregation. The [evaluation protocol](evaluation.md) gives the exact manuscript scope; reproducing the reported numbers also requires those dataset frames and annotations. Pruned-detector results are retained for comparison, but their weights are not part of this release.

For component ablation:

```python
from nahctrack import NAHCTrack, TrackerConfig

tracker = NAHCTrack(frame_rate=25, config=TrackerConfig.from_ablation("AB"))
```

Supported configurations are `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` and `ABC`. A enables CIAN, B enables the complete high-confidence policy, and C enables low-confidence screening. See [results](results.md) and the [configuration source](../src/chart/config.py).

## Timing

Keep hardware, power mode, thread settings, precision, batch size, resolution and frame set fixed. Warm up before measurement and report the number of measured frames. Cached-detection tracking, fresh detection plus tracking, and decoded/displayed video loops have different timing boundaries. The reported comparison measures tracking only; do not convert it into complete-system FPS or add detector measurements from another run to it.
