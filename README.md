<div align="center">

<img src="assets/banner.svg" alt="CHART — Confidence- and History-Aware Real-Time Tracking" width="100%">

**A detector-independent, appearance-free extension of ByteTrack for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Method](docs/method.md) · [Results](#reported-results) · [API](docs/api.md)

</div>

CHART uses the confidence of the current detection and the motion history of each track to maintain vehicle identities through partial observations, scale changes and occlusion. It adds **CIAN** for adaptive Kalman noise and **HC-IoU** for history-supported association. It requires **no appearance encoder and no tracker checkpoint**.

<p align="center">
  <img src="assets/overview.png" alt="CHART processing: adaptive prediction, high-score recovery, low-score screening and adaptive update" width="100%">
</p>

| Component | What it changes |
|:--|:--|
| **CIAN** | Uses the last accepted innovation to adapt process noise, and detection confidence to adapt observation noise. |
| **High-score HC-IoU** | Uses a point estimate of motion-compensated historical overlap to recover identities. |
| **Low-score HC-IoU** | Uses an interval of historical overlap to screen weak continuations. |

The public package contains the tracker, a matched ByteTrack baseline, detection-file inference, a synthetic demo and tests. **Detector weights, detector training data, videos and private detection caches are not included.** Any detector can supply boxes in the documented format.

## Quick start

Use Python 3.10 or later in a clean virtual environment. From the repository directory:

```bash
python -m pip install -e .
python -m chart demo --output runs/demo
```

The demo generates synthetic detections, track results and an SVG preview locally. Optional animated output:

```bash
python -m pip install -e ".[demo]"
python -m chart demo --output runs/demo --gif
```

<p align="center">
  <img src="assets/synthetic_demo.gif" alt="Synthetic detections and CHART track identities over time" width="780">
  <br><sub>Synthetic demonstration of the input/output workflow; it is not a benchmark sequence or evidence of tracking accuracy.</sub>
</p>

### Use your own detector

```python
import numpy as np
from chart import CHART

tracker = CHART(frame_rate=30)

# One row per detection: x1, y1, x2, y2, confidence, class_id.
# Coordinates are pixels in the original image, not normalized values.
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# Each row: x1, y1, x2, y2, track_id, confidence, class_id, detection_index.
```

Call `update` once for **every frame**, including frames with no detections. Use `tracker.reset()` at the start of a new video. Association is class-agnostic; select the target classes before passing detections if cross-class matches would be inappropriate. See the [full input and output contract](docs/api.md).

### Track a detection file

```bash
python -m chart track \
  --detections examples/detections.csv \
  --output runs/tracks.txt \
  --height 540 --width 960 \
  --frame-rate 30 --num-frames 180
```

The CSV header is `frame,x1,y1,x2,y2,score,class_id`. Frame numbers start at one. The command writes ten-column MOT-style results; [API documentation](docs/api.md#detection-files-and-mot-style-output) explains empty frames and class labels.

## Reported results

The manuscript evaluates four UA-DETRAC sequences and four RoundaboutHD camera views, each with CDFF-DETR and its pruned variant. The entries below are **ByteTrack → CHART**; arrows indicate the preferred metric direction.

| Dataset | Detector | HOTA ↑ | IDF1 ↑ | ID switches ↓ |
|:--|:--|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 73.74 → **76.64** | 89.62 → **92.15** | 7 → **3** |
| UA-DETRAC | CDFF-DETR, pruned | 75.85 → **78.70** | 91.10 → **94.19** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 45.06 → **47.72** | 45.69 → **48.50** | 109 → **73** |
| RoundaboutHD | CDFF-DETR, pruned | 44.76 → **47.54** | 45.01 → **48.14** | 110 → **71** |

HOTA and IDF1 are percentages, macro-averaged over four sequences or cameras; ID switches are summed. CHART improves ByteTrack in all four settings and has the fewest switches among the 14 compared configurations, with one tie. This does not mean it leads every tracker in HOTA or IDF1. The views were used during method development; these are internal-validation results.

[Download the numbers](results/paper_summary.csv) · [Evaluation protocol and timing](docs/evaluation.md) · [What can be reproduced](docs/reproducibility.md)

## Deployment

On a Jetson Orin Nano Super, overlapping GPU detection of the next frame with CPU tracking and drawing of the current frame raises measured screen throughput from **11.25 to 21.34 FPS**. This paired experiment uses a prerecorded **1280 × 720** video, **640 × 640** FP16 detector input and batch size one. It includes decoding and display; it is a different protocol from the workstation detection-plus-tracking timings.

The detector engine and application are not included in this tracker release. The [deployment note](docs/deployment.md) gives the scheduling design, measured stage times and the pending live-camera protocol.

## Repository guide

| Path | Contents |
|:--|:--|
| [`src/chart/`](src/chart/) | Public API and tracking implementation |
| [`examples/`](examples/) | Small synthetic detection input |
| [`tests/`](tests/) | Executable tracker checks |
| [`docs/method.md`](docs/method.md) | CIAN, HC-IoU and a code map |
| [`docs/api.md`](docs/api.md) | Integration, file formats and lifecycle behavior |
| [`docs/evaluation.md`](docs/evaluation.md) | Dataset, metric and timing definitions |
| [`docs/reproducibility.md`](docs/reproducibility.md) | Release scope and reproduction steps |
| [`results/`](results/) | Aggregate numbers reported in the manuscript |

For exact reference regression, use the tested dependency versions before running the checks:

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
```

## Manuscript and acknowledgment

**CHART: Confidence- and History-Aware Real-Time Tracking for Roadside Vehicles**

The manuscript is being prepared for publication. A public paper link and verified citation metadata will be added when available.

CHART builds on [ByteTrack](https://github.com/FoundationVision/ByteTrack) and the [BoxMOT](https://github.com/mikel-brostrom/boxmot) implementation lineage. ByteTrack is distributed under the MIT license; the included BoxMOT-derived code is subject to AGPL-3.0. This repository is released under [AGPL-3.0](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and retained notices.
