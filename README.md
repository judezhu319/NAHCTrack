<div align="center">

<img src="assets/banner.svg" alt="CHART — Confidence- and History-Aware Real-Time Tracking" width="100%">

**A detector-independent, appearance-free extension of ByteTrack for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Method](docs/method.md) · [Results](#reported-results) · [Ablation](docs/ablation.md) · [API](docs/api.md)

</div>

<p align="center"><sub>Manuscript companion · revision 31 · Python package 0.1.0</sub></p>

CHART uses the confidence of the current detection and the motion history of each track to maintain vehicle identities through partial observations, scale changes and occlusion. It adds **CIAN** for adaptive Kalman noise and **HC-IoU** for history-supported association. It requires **no appearance encoder and no tracker checkpoint**.

<p align="center">
  <img src="assets/overview.png" alt="Paper pipeline: pruned detector, CIAN, high/low-score HC-IoU, track identities and overlapped Jetson deployment" width="100%">
</p>

The diagram follows the paper from detector preparation to roadside deployment. This release provides the **tracking stage**; detector checkpoints and the deployment application remain external. The 31.9% operation reduction shown in the diagram refers to the UA-DETRAC detector pair.

| Component | What it changes |
|:--|:--|
| **CIAN** | Uses the last accepted innovation to adapt process noise, and detection confidence to adapt observation noise. |
| **High-score HC-IoU** | Uses a point estimate of motion-compensated historical overlap to recover identities. |
| **Low-score HC-IoU** | Uses an interval of historical overlap to screen weak continuations. |

<details>
<summary><strong>Explore the CIAN and HC-IoU mechanisms</strong></summary>

<img src="assets/cian.png" alt="CIAN noise multipliers, confidence response and causal update order" width="100%">

The ellipses illustrate covariance, not a separate association gate. Process-noise scaling changes uncertainty; confidence changes how much a matched box moves the posterior. The diagram abbreviates process-noise scaling; the exact rule applies clipping both before and after the small-box factor, as specified in the [method equations](docs/method.md). With prediction 100, observation 110 and both baseline variances equal to 4, confidence 0.2 yields 104.17 and confidence 0.9 yields 105.88.

<img src="assets/history.png" alt="Motion-compensated historical overlap and the two calibrated association stages" width="100%">

High scores use point support for identity recovery; low scores use interval support to screen weak continuations. See the [equations and code map](docs/method.md).

</details>

The public package contains the tracker, a matched ByteTrack baseline, detection-file inference, a synthetic demo and tests. **Detector weights, detector training data, source videos and private detection caches are not included.** Any detector can supply boxes in the documented format.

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

The corresponding changes relative to ByteTrack make the accuracy–time trade-off explicit:

| Setting | Δ HOTA (pp) | Δ IDF1 (pp) | Δ ID switches | Δ time (ms/frame) |
|:--|--:|--:|--:|--:|
| UA · CDFF-DETR | +2.90 | +2.53 | −4 | +18.10 |
| UA · pruned | +2.85 | +3.09 | −2 | +17.21 |
| RoundaboutHD · CDFF-DETR | +2.66 | +2.81 | −36 | +71.76 |
| RoundaboutHD · pruned | +2.78 | +3.13 | −39 | +70.32 |

On the measured workstation, CHART runs at 19.5/21.1 FPS on UA-DETRAC and 8.2/8.5 FPS on RoundaboutHD with the original/pruned detector, below the source rates of 25/15 FPS. The Jetson throughput experiment below measures a separate overlapped pipeline.

<details>
<summary><strong>View the four-way identity–accuracy–time comparison</strong></summary>

<img src="assets/comparison.png" alt="Four 3D comparisons of ID switches, IDF1 and total processing time" width="100%">

The red volume marks configurations jointly dominated by CHART on the three plotted axes, with at least one strict improvement. StrongSORT++ (†) includes full-sequence AFLink/GSI post-processing; that time is not online latency.

</details>

[Full 14-configuration comparison](docs/results.md) · [All 56 comparison rows](results/tracker_comparison.csv) · [Evaluation and timing](docs/evaluation.md) · [Reproduction scope](docs/reproducibility.md)

### What each module contributes

The eight-combination ablation separates **A: CIAN**, **B: high-score HC-IoU** and **C: low-score HC-IoU**. A alone raises HOTA by 0.84–2.19 points. Adding B to A reduces switches from 6→3, 1→0, 105→74 and 105→71 across the four settings. Adding C to AB raises HOTA by 0.30–0.76 points and raises IDF1 in all four settings.

ABC gives the highest HOTA and IDF1 among the eight combinations, including ties. The minimum switch count need not belong to ABC: on RoundaboutHD with the original detector, B alone gives 71 switches and ABC gives 73. [Read the complete ablation and its interpretation](docs/ablation.md).

### Detector compression

The paper compares **YOLOv8s, YOLO11s, RT-DETR-R18, CDFF-DETR and pruned CDFF-DETR** on both datasets. For the UA-DETRAC pair, 41 of 149 aligned layers are narrower and operations fall by **31.9%**; the RoundaboutHD reduction is **25.9%**, with a Faster_Block/CGLU architecture change also present in that pair.

| Dataset | CDFF-DETR → pruned detector time (ms) | Time reduction | Detection AP change (pp) |
|:--|--:|--:|--:|
| UA-DETRAC | 39.27 → 35.43 | 9.8% | +0.27 |
| RoundaboutHD | 31.14 → 23.93 | 23.2% | −0.50 |

These detector-only measurements use the historical five-model benchmark: preprocessing, inference and postprocessing, with 240 observations per model. They are a separate batch from the complete tracking timings above. Changes are calculated before rounding. YOLO models use fewer operations and have lower detector latency; the compression gains are relative to unpruned CDFF-DETR. [All ten detector configurations, validation input sizes and layer profile](docs/compression.md) · [Detector comparison CSV](results/detector_comparison.csv).

## Deployment

On a Jetson Orin Nano Super, overlapping GPU detection of the next frame with CPU tracking and drawing of the current frame raises measured screen throughput from **11.25 to 21.34 FPS**. This paired experiment uses a prerecorded **1280 × 720** video, **640 × 640** FP16 detector input and batch size one. It includes decoding and display; it is a different protocol from the workstation detection-plus-tracking timings.

Live-camera measurements and field photographs are pending. The revision 31 protocol uses **30 warm-up frames and at least 60 seconds per run**, reports output throughput and read-to-output latency P95 separately, and records processed/dropped frames and queue policy. The detector engine and application are not included in this tracker release. The [deployment note](docs/deployment.md) gives the scheduling design, measured replay times and field-test record.

## Repository guide

| Path | Contents |
|:--|:--|
| [`src/chart/`](src/chart/) | Public API and tracking implementation |
| [`examples/`](examples/) | Small synthetic detection input |
| [`tests/`](tests/) | Executable tracker checks |
| [`docs/method.md`](docs/method.md) | CIAN, HC-IoU and a code map |
| [`docs/api.md`](docs/api.md) | Integration, file formats and lifecycle behavior |
| [`docs/evaluation.md`](docs/evaluation.md) | Dataset, metric and timing definitions |
| [`docs/results.md`](docs/results.md) | Complete 14-configuration comparison |
| [`docs/ablation.md`](docs/ablation.md) | Eight combinations and module-level evidence |
| [`docs/compression.md`](docs/compression.md) | Five-detector comparison, compression and layer-width profile |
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
