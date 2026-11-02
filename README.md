<div align="center">

<img src="assets/banner.svg" alt="NAHCTrack — Noise-Adaptive and History-Calibrated Tracking" width="100%">

**Appearance-free multi-object tracking for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Method](docs/method.md) · [Results](#reported-results) · [Supplementary experiments](docs/supplementary.md) · [API](docs/api.md)

</div>

<p align="center"><sub>November 1, 2026 Sensors manuscript · Python package 0.3.0 · AGPL-3.0</sub></p>

**NAHCTrack** combines noise-adaptive Kalman estimation (**CIAN**) with history-calibrated association (**HC-IoU**). It extends ByteTrack using detection confidence and accepted box histories, without an appearance network or a learned tracker checkpoint. Version 0.3.0 follows the Sensors manuscript configuration: a sharper confidence-to-noise response, a 16-observation history and no small-target damping. Existing CHART imports remain supported.

<img src="assets/overview.png" alt="NAHCTrack pipeline: CIAN prediction, history-calibrated high- and low-confidence association, update and track management" width="100%">

| Component | Role |
|:--|:--|
| **CIAN** | Adapts process covariance using the previous accepted innovation and observation covariance using the current detection confidence. |
| **High-confidence HC-IoU** | Checks competing identities and recovers residual lost tracks using motion-compensated history. |
| **Low-confidence HC-IoU** | Uses a calibrated overlap interval to screen weak continuations. |
| **Edge deployment** | Overlaps GPU detection with ordered CPU tracking and display; the paper reports throughput and latency separately. |

This repository releases the tracking implementation, a matched ByteTrack baseline, tests, aggregate results and selected paper figures. **Detector weights, exported models, source videos, private detection caches and the deployment application are not distributed.** Your detector supplies boxes through the documented interface.

## Quick start

Use Python 3.10 or later. Clone the repository and install it:

```bash
git clone https://github.com/judezhu408/NAHCTrack.git
cd NAHCTrack
python -m pip install -e .
python -m nahctrack demo --output runs/demo
```

For an animated synthetic example:

```bash
python -m pip install -e ".[demo]"
python -m nahctrack demo --output runs/demo --gif
```

<p align="center"><img src="assets/synthetic_demo.gif" alt="Synthetic detection and NAHCTrack identity demonstration" width="780"><br><sub>Synthetic input/output example; not a traffic benchmark.</sub></p>

### Use your detector

```python
import numpy as np
from nahctrack import NAHCTrack

tracker = NAHCTrack(frame_rate=30)
# x1, y1, x2, y2, confidence, class_id in original-image pixels.
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# Output: x1, y1, x2, y2, track_id, confidence, class_id, detection_index.
```

Call `update` for every frame, including empty frames, and `reset()` for a new video. Association is class-agnostic; select the target classes before tracking. The [API guide](docs/api.md) covers lifecycle behavior and coordinate conversion.

```bash
python -m nahctrack track --detections examples/detections.csv --output runs/tracks.txt --height 540 --width 960 --frame-rate 30 --num-frames 180
```

The CSV header is `frame,x1,y1,x2,y2,score,class_id`; frames start at one. Existing `from chart import CHART`, `python -m chart` and `chart-mot` integrations remain supported. The installable distribution retains the name `chart-mot`; no PyPI publication is claimed.

## Reported results

The Sensors manuscript compares **22 tracker configurations**, two detectors and two datasets. The main evaluation uses four UA-DETRAC sequences and four RoundaboutHD views, with one shared parking-region evaluation rule for the RoundaboutHD methods. Entries below show **ByteTrack → NAHCTrack**.

| Dataset | Detector | HOTA ↑ | AssA ↑ | IDF1 ↑ | ID switches ↓ |
|:--|:--|--:|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 74.59 → **80.96** | 74.85 → **80.98** | 90.77 → **94.08** | 5 → **2** |
| UA-DETRAC | Pruned CDFF-DETR | 77.01 → **82.83** | 77.86 → **83.38** | 93.10 → **95.78** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 67.60 → **76.60** | 65.79 → **75.82** | 77.01 → **82.89** | 102 → **67** |
| RoundaboutHD | Pruned CDFF-DETR | 67.66 → **76.46** | 66.11 → **75.69** | 76.85 → **82.41** | 95 → **69** |

Percentage metrics are averaged equally over four sequences; IDSW is summed. NAHCTrack reduces the total switch count from **204 to 138 (−32.4%)** and ranks among the top two for IDSW in all four settings. It leads HOTA, AssA and IDF1 with pruned UA-DETRAC detections and with both RoundaboutHD detectors. On RoundaboutHD, MotionTrack has fewer switches, while SparseTrack and TrackSSM have higher MOTA. The selected views also informed parameter development.

<img src="assets/comparison.png" alt="Twenty-two tracker configurations in four IDSW–HOTA–IDF1 comparisons" width="100%">

The three axes show **IDSW, HOTA and IDF1**. Axis projections preserve the actual metric positions; hollow/filled markers distinguish configurations without/with ReID. The hollow red star denotes NAHCTrack. Shading marks the region with no fewer switches and no higher HOTA or IDF1 than NAHCTrack. The [full results](docs/results.md) and [88-row CSV](results/tracker_comparison.csv) include SparseTrack, MotionTrack, ConfTrack, TrackSSM, SU-T and SRITrack.

### Tracking cost

| Setting | NAHCTrack (ms/frame) |
|:--|--:|
| UA · CDFF-DETR | 13.14 |
| UA · pruned | 13.22 |
| RoundaboutHD · CDFF-DETR | 36.26 |
| RoundaboutHD · pruned | 36.13 |

These values measure the tracking stage, excluding detector inference, decoding and display. They are **not complete-system FPS**. NAHCTrack uses no ReID network; its tracking cost is 81.7%–85.4% below the fastest tested ReID configuration in each setting. [Timing boundaries and hardware](docs/evaluation.md) distinguish current tracking measurements, archived pipeline measurements and embedded display throughput.

### Component and parameter studies

The [eight-combination ablation](docs/ablation.md) includes CIAN (A), high-confidence HC-IoU (B) and low-confidence HC-IoU (C) under the final common parameters. The [eight-parameter sensitivity study](docs/supplementary.md) publishes all 98 dataset-level points. Earlier experiments using different defaults or evaluation scopes remain in the [archive](results/archive/README.md).

<details>
<summary><strong>CIAN, HC-IoU and parameter sensitivity</strong></summary>

<img src="assets/cian.png" alt="CIAN process and observation noise under the final parameters" width="100%">
<img src="assets/history.png" alt="Motion-aligned history and calibrated high- and low-confidence association" width="100%">
<img src="assets/sensitivity-observation.png" alt="Sensitivity of detection grouping and state estimation parameters" width="100%">
<img src="assets/sensitivity-history.png" alt="Sensitivity of association and history parameters" width="100%">

The [method note](docs/method.md) defines the equations and maps them to the implementation. The selected parameters are shared across the two datasets; individual metrics need not peak at the same value.

</details>

### Qualitative results

<img src="assets/qualitative-identity.png" alt="Eight-method comparison of identity preservation before, during and after occlusion" width="100%">

In the two illustrated occlusion windows, NAHCTrack preserves the same identity and matches **72/73** and **58/61** ground-truth observations. The eight-row figures use the same frames and crops for every method. The [qualitative analysis](docs/qualitative.md) also presents trajectory continuity and spatial misses: the longest same-ID runs reach **140 and 119 frames**, tied with TrackSSM, while misses fall by **38.6% and 61.1%** relative to ByteTrack in the selected heatmap regions.

## Embedded deployment

The latest manuscript includes six inference backends on **Jetson Orin Nano Super**. With a `640 × 640`, batch-one input, TRT FP16 achieves **27.41 / 21.53 detector FPS** on the UA-DETRAC / RoundaboutHD models. Compared with PyTorch FP32, detector time falls by **62.2% / 59.5%** and energy per frame by **71.6% / 60.7%**, with AP changes of **−0.14 / −1.09 points**. [All 12 backend results](results/jetson_backends.csv).

<img src="assets/schedule.png" alt="Serial and overlapped frame scheduling, GPU transfers, CPU tracking and display timing" width="100%">

In the same-batch, three-repeat 720p replay experiment, overlap raises display throughput from **11.43 to 20.31 FPS**, while mean per-frame latency increases from **87.39 to 98.36 ms**. Earlier replay values are archived separately. The manuscript also demonstrates roadside capture, tracking and display at `640 × 480`; that field demonstration is distinct from the timed replay. [Hardware, measurement boundaries and latency table](docs/deployment.md).

The [compression note](docs/compression.md) reports the six-setting AP recomputation and measured detector times: pruning reduces detector time by 15.1% on UA-DETRAC and 13.3% on RoundaboutHD. It keeps source measurements and manuscript transcriptions separate where they differ. The Jetson replay above uses an earlier frozen tracker configuration; it has not been remeasured with version 0.3.0 defaults.

## Repository guide

| Location | Contents |
|:--|:--|
| [`src/nahctrack/`](src/nahctrack/) | Current public import and module entry point |
| [`src/chart/`](src/chart/) | Shared tracking implementation and compatible legacy entry point |
| [`docs/method.md`](docs/method.md), [`docs/api.md`](docs/api.md) | Equations, code map and integration |
| [`docs/results.md`](docs/results.md), [`docs/supplementary.md`](docs/supplementary.md) | 22-configuration comparison, ablation and sensitivity |
| [`docs/reproducibility.md`](docs/reproducibility.md) | Included components, external inputs and reproduction steps |
| [`results/`](results/) | Aggregate data and measurement definitions |
| [`tests/`](tests/) | Reference regression, API and CLI checks |

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
```

## Manuscript and acknowledgment

**NAHCTrack — Noise-Adaptive and History-Calibrated Tracking** accompanies the manuscript on real-time roadside vehicle tracking through noise adaptation and history-calibrated association. Publication metadata and a public paper link will be added when available.

The implementation builds on [ByteTrack](https://github.com/FoundationVision/ByteTrack) and the [BoxMOT](https://github.com/mikel-brostrom/boxmot) lineage. The repository is released under [AGPL-3.0](LICENSE), with retained MIT ByteTrack and other [third-party notices](THIRD_PARTY_NOTICES.md).
