<div align="center">

<img src="assets/banner.svg" alt="NAHCTrack — Noise-Adaptive and History-Calibrated Tracking" width="100%">

**Appearance-free multi-object tracking for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Method](docs/method.md) · [Results](#reported-results) · [Supplementary experiments](docs/supplementary.md) · [API](docs/api.md)

</div>

<p align="center"><sub>October 29, 2026 manuscript and E1–E4 experiments · Python package 0.2.0 · AGPL-3.0</sub></p>

**NAHCTrack** combines noise-adaptive Kalman estimation (**CIAN**) with history-calibrated association (**HC-IoU**). It extends ByteTrack using detection confidence and accepted box histories, without an appearance network or a learned tracker checkpoint. The repository previously used the name CHART; the new name describes the same tracking mechanism and defaults.

<img src="assets/overview.png" alt="NAHCTrack pipeline: CIAN prediction, history-calibrated high- and low-confidence association, update and track management" width="100%">

| Component | Role |
|:--|:--|
| **CIAN** | Adapts process covariance using the previous accepted innovation and observation covariance using the current detection confidence. |
| **High-confidence HC-IoU** | Checks competing identities and recovers residual lost tracks using motion-compensated history. |
| **Low-confidence HC-IoU** | Uses a calibrated overlap interval to screen weak continuations. |
| **Edge deployment** | Overlaps GPU detection with ordered CPU tracking and display; the paper reports throughput and latency separately. |

This repository releases the tracking implementation, a matched ByteTrack baseline, tests, aggregate results and selected paper figures. **Detector weights, exported models, source videos, private detection caches and the deployment application are not distributed.** Your detector supplies boxes through the documented interface.

## Quick start

Use Python 3.10 or later. From the cloned repository:

```bash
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

The current manuscript compares **16 tracker configurations**, two detectors and two datasets. The main evaluation uses four UA-DETRAC sequences and four RoundaboutHD views. Entries below show **ByteTrack → NAHCTrack**.

| Dataset | Detector | HOTA ↑ | IDF1 ↑ | ID switches ↓ |
|:--|:--|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 73.74 → **76.64** | 89.62 → **92.15** | 7 → **3** |
| UA-DETRAC | Pruned CDFF-DETR | 75.85 → **78.70** | 91.10 → **94.19** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 45.06 → **47.72** | 45.69 → **48.50** | 109 → **73** |
| RoundaboutHD | Pruned CDFF-DETR | 44.76 → **47.54** | 45.01 → **48.14** | 110 → **71** |

HOTA and IDF1 are percentages averaged equally over four sequences; IDSW is summed. NAHCTrack reduces switches by **35.5% in total relative to ByteTrack** and achieves the lowest switch count in all four comparisons, including ties. Its main advantage is identity continuity; other methods achieve higher HOTA or IDF1 in several settings. These selected views were used during method development.

<img src="assets/comparison.png" alt="Sixteen tracker configurations: mean processing time versus IDF1, with bubble size encoding identity switches" width="100%">

The plot uses total measured processing time on a logarithmic axis, IDF1 vertically and bubble size for IDSW. Hollow/filled markers distinguish methods without/with ReID. StrongSORT++ includes amortized offline AFLink/GSI. The [full results](docs/results.md) and [64-row CSV](results/tracker_comparison.csv) retain every method, including FastTracker and TrackTrack.

### Detection and tracking costs

| Setting | Detector (ms/frame) | Tracker (ms/frame) | Total (ms/frame) | Rate (FPS) |
|:--|--:|--:|--:|--:|
| UA · CDFF-DETR | 39.56 | 11.37 | 51.35 | 19.5 |
| UA · pruned | 35.60 | 11.31 | 47.33 | 21.1 |
| RoundaboutHD · CDFF-DETR | 48.12 | 73.55 | 122.01 | 8.2 |
| RoundaboutHD · pruned | 44.54 | 72.91 | 117.82 | 8.5 |

These are NAHCTrack workstation measurements. Detection includes preprocessing, inference and postprocessing; tracking includes the tracker call and result formatting. Total time also includes the small gaps between stages. The [timing table](results/timing_stages.csv) reports all methods and repeat-level standard deviations. Online measurements exclude decoding, drawing and disk output. Historical and newly measured batches have different thread settings, documented in the [protocol](docs/evaluation.md); total-time differences are not all tracker overhead.

### What the supplementary experiments show

| Experiment | Main observation | Data |
|:--|:--|:--|
| **E1 · Parking-region evaluation** | On pruned RoundaboutHD, fixed static-output filtering changes NAHCTrack MOTA from −93.52 to 55.31 and IDF1 from 48.14 to 74.51, while IDSW remains 71. This changes the evaluation scope, not the tracker. | [Original](results/parking_original.csv) · [Filtered](results/parking_filtered.csv) |
| **E2 · Parameter sensitivity** | Six one-at-a-time sweeps retain the original defaults. Nearby process-noise caps are stable; no single setting maximizes every metric. | [70 rows](results/sensitivity.csv) |
| **E3 · Noise replacement** | With association fixed, CIAN has the fewest RoundaboutHD switches (71). NSA-KF and DANKF-style yield higher HOTA; all five alternatives are reported. | [10 rows](results/noise_ablation.csv) |
| **E4 · Stage timing** | Directly measured detection and tracking stages separate detector costs from association overhead. StrongSORT++ retains its complete-sequence offline timing. | [64 rows](results/timing_stages.csv) |

[Read the protocols and full interpretation](docs/supplementary.md) · [Eight-combination component ablation](docs/ablation.md)

<details>
<summary><strong>CIAN, HC-IoU and sensitivity figures</strong></summary>

<img src="assets/cian.png" alt="Standardized innovation, confidence response and causal CIAN update order" width="100%">
<img src="assets/history.png" alt="Historical overlap, reliability and high- and low-confidence association" width="100%">
<img src="assets/sensitivity.png" alt="Six parameter sweeps on UA-DETRAC and RoundaboutHD" width="100%">

The [method note](docs/method.md) defines the symbols and maps them to the implementation. Sensitivity timings come from their own measurement batch; the documented repeat variation is retained.

</details>

## Embedded deployment

The latest manuscript includes six inference backends on **Jetson Orin Nano Super**. With a `640 × 640`, batch-one input, TRT FP16 achieves **27.41 / 21.53 detector FPS** on the UA-DETRAC / RoundaboutHD models. Compared with PyTorch FP32, detector time falls by **62.2% / 59.5%** and energy per frame by **71.6% / 60.7%**, with AP changes of **−0.14 / −1.09 points**. [All 12 backend results](results/jetson_backends.csv).

<img src="assets/schedule.png" alt="Serial and overlapped frame scheduling, GPU transfers, CPU tracking and display timing" width="100%">

In the same-batch, three-repeat 720p replay experiment, overlap raises display throughput from **11.43 to 20.31 FPS**, while mean per-frame latency increases from **87.39 to 98.36 ms**. Earlier replay values are archived separately. The manuscript also demonstrates roadside capture, tracking and display at `640 × 480`; that field demonstration is distinct from the timed replay. [Hardware, measurement boundaries and latency table](docs/deployment.md).

Detector compression is described in the [compression note](docs/compression.md). Its current manuscript table and the archived v31 profiler have different reported operation counts; they are kept separate rather than combined into a single derived speedup.

## Repository guide

| Location | Contents |
|:--|:--|
| [`src/nahctrack/`](src/nahctrack/) | Current public import and module entry point |
| [`src/chart/`](src/chart/) | Shared tracking implementation and compatible legacy entry point |
| [`docs/method.md`](docs/method.md), [`docs/api.md`](docs/api.md) | Equations, code map and integration |
| [`docs/results.md`](docs/results.md), [`docs/supplementary.md`](docs/supplementary.md) | Main comparison and E1–E4 experiments |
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
