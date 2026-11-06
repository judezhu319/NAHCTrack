# NAHCTrack

**Noise-Adaptive and History-Calibrated Tracking for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Method](docs/method.md) · [Detectors](docs/detectors.md) · [Pruning](docs/pruning.md) · [RoundaboutHD reproduction](docs/roundabout_reproduction.md) · [Results](docs/results.md) · [API](docs/api.md)

NAHCTrack extends ByteTrack with **CIAN**, which adapts Kalman process and observation noise, and **HC-IoU**, which calibrates association using accepted box histories. The tracker needs no appearance network or learned tracker weights.

**Reproduce the RoundaboutHD comparison:** the [reproduction guide](docs/roundabout_reproduction.md) provides the original 12.3M CDFF-DETR model, the exact 7,200-frame subset, annotations and detection caches, with commands for the ByteTrack and NAHCTrack rows.

## Method overview

<a href="assets/overview.png"><img src="assets/overview.png" alt="Compression and fine-tuning, NAHCTrack tracking, and Jetson edge deployment" width="100%"></a>

The pipeline connects **detector compression and fine-tuning**, **NAHCTrack association**, and **edge deployment**. CIAN adapts prediction covariance from the last accepted innovation and observation covariance from the current detection confidence. HC-IoU uses motion-aligned box histories to refine high-confidence assignments, recover lost tracks and continue unmatched tracks with low-confidence detections. TensorRT FP16 and overlapping CPU/GPU work support the deployment stage.

See the [method guide](docs/method.md) for equations and implementation details. The overview retains the latest manuscript's original labels.

## Key results

<a href="assets/comparison.png"><img src="assets/comparison.png" alt="IDSW, HOTA and IDF1 for 26 tracker configurations in four dataset-detector settings" width="100%"></a>

The red open star denotes NAHCTrack; hollow markers omit ReID and filled markers use it. Dashed arrows connect ByteTrack to NAHCTrack. Rows show UA-DETRAC and RoundaboutHD; columns show original and pruned CDFF-DETR. The shaded region has no fewer switches and no higher HOTA or IDF1 than NAHCTrack. Against the included ByteTrack baseline, HOTA improves by 5.82–9.00 percentage points across the four settings, and total IDSW falls from 204 to 138.

## Benchmark tables

Both tables retain all 26 tracker configurations and both detector settings from the manuscript. NAHCTrack and the included ByteTrack baseline receive the same detections.

### UA-DETRAC

Each cell reports **original / pruned CDFF-DETR**. † uses ReID.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| SORT | 77.20 / 77.70 | 75.82 / 76.34 | 91.78 / 91.52 | 91.29 / 91.28 | 28 / 24 | 1.41 / 1.22 |
| **ByteTrack** | 74.59 / 77.01 | 74.85 / 77.86 | 83.78 / 85.97 | 90.77 / 93.10 | 5 / 2 | 2.11 / 1.95 |
| OC-SORT | **82.06** / 82.54 | **81.96** / 82.34 | **92.17** / **92.04** | **94.65** / 94.60 | 6 / 3 | 2.10 / 2.17 |
| MotionTrack | 76.24 / 79.20 | 74.65 / 77.90 | 86.29 / 88.93 | 88.87 / 90.61 | 5 / 1 | 2.62 / 2.19 |
| Hybrid-SORT | 78.77 / 80.86 | 79.63 / 80.83 | 86.44 / 89.49 | 92.99 / 93.52 | 11 / 3 | 2.82 / 2.77 |
| SFSORT | 79.58 / 80.91 | 79.03 / 79.63 | 89.42 / 91.33 | 92.38 / 92.18 | 16 / 20 | **0.90** / **0.76** |
| BoostTrack | 74.16 / 78.37 | 75.24 / 78.30 | 80.64 / 87.95 | 88.67 / 92.51 | 29 / 13 | 2.39 / 2.55 |
| COTracker | 73.05 / 74.42 | 73.67 / 75.12 | 86.64 / 87.77 | 92.11 / 93.02 | 2 / 5 | **0.90** / 0.86 |
| SparseTrack | 79.72 / 82.16 | 79.59 / 82.25 | 89.82 / 91.80 | 93.19 / 94.94 | 4 / 3 | 1.53 / 1.47 |
| FastTracker | 75.20 / 76.22 | 75.53 / 76.69 | 85.12 / 85.58 | 91.36 / 91.99 | 3 / 2 | 1.52 / 1.53 |
| SU-T | 79.12 / 80.60 | 79.64 / 80.50 | 87.25 / 89.17 | 93.31 / 93.30 | 4 / 2 | 5.68 / 5.44 |
| TrackSSM | 79.44 / 81.49 | 79.45 / 81.43 | 88.44 / 90.27 | 92.90 / 94.04 | 41 / 49 | 6.82 / 6.67 |
| CHTracker | 80.65 / 81.50 | 80.46 / 80.86 | 90.44 / 91.23 | 93.56 / 93.28 | 15 / 15 | 2.39 / 2.13 |
| Deep SORT † | 74.64 / 75.31 | 73.58 / 74.13 | 86.15 / 86.82 | 89.22 / 89.17 | 34 / 27 | 92.05 / 92.22 |
| BoT-SORT † | 78.99 / 81.14 | 78.94 / 81.20 | 88.69 / 90.42 | 93.05 / 94.39 | 3 / 1 | 97.20 / 98.70 |
| StrongSORT † | 73.67 / 78.07 | 74.72 / 77.05 | 77.86 / 87.03 | 86.64 / 89.74 | 36 / 35 | 99.04 / 100.31 |
| StrongSORT++ † | 73.42 / 78.89 | 74.63 / 78.76 | 77.10 / 86.78 | 86.51 / 90.90 | 23 / 13 | 102.02 / 101.06 |
| Deep OC-SORT † | 81.30 / 82.30 | 80.84 / 82.09 | 91.68 / 91.72 | 93.85 / 94.58 | 17 / 8 | 95.12 / 91.32 |
| ConfTrack † | 76.50 / 78.44 | 76.82 / 78.41 | 90.00 / 91.21 | 94.00 / 94.23 | 19 / 15 | 90.20 / 90.01 |
| Hybrid-SORT + ReID † | 77.97 / 80.11 | 77.30 / 79.00 | 87.47 / 89.92 | 90.91 / 92.03 | 24 / 15 | 101.41 / 92.30 |
| BoostTrack + ReID † | 73.57 / 77.83 | 74.05 / 77.36 | 80.51 / 87.69 | 87.50 / 91.71 | 59 / 31 | 97.53 / 87.46 |
| COTracker + ReID † | 71.71 / 73.61 | 73.08 / 74.79 | 83.10 / 85.57 | 91.87 / 93.02 | 2 / 4 | 94.98 / 76.14 |
| TrackTrack † | 77.58 / 80.09 | 77.87 / 80.09 | 85.60 / 88.42 | 91.92 / 92.91 | **1** / 3 | 97.36 / 90.02 |
| SRITrack † | 75.84 / 77.88 | 71.97 / 73.85 | 89.42 / 91.45 | 85.30 / 86.60 | 32 / 29 | 91.80 / 88.47 |
| CHTracker + ReID † | 80.13 / 81.57 | 79.60 / 80.80 | 90.22 / 91.48 | 92.74 / 93.31 | 16 / 20 | 79.34 / 72.85 |
| **NAHCTrack** | 80.96 / **82.83** | 80.98 / **83.38** | 90.70 / 91.45 | 94.08 / **95.78** | 2 / **0** | 13.14 / 13.22 |
| NAHCTrack − ByteTrack | +6.37 / +5.82 | +6.13 / +5.52 | +6.92 / +5.48 | +3.31 / +2.68 | −3 / −2 | +11.03 / +11.27 |

### RoundaboutHD

Each cell reports **original / pruned CDFF-DETR**. † uses ReID.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| SORT | 63.81 / 63.77 | 57.05 / 56.32 | 76.71 / 78.36 | 65.63 / 65.18 | 215 / 215 | 2.86 / 2.40 |
| **ByteTrack** | 67.60 / 67.66 | 65.79 / 66.11 | 72.38 / 72.19 | 77.01 / 76.85 | 102 / 95 | 4.36 / 4.15 |
| OC-SORT | 73.20 / 73.67 | 70.39 / 70.52 | 78.06 / 79.64 | 76.09 / 76.78 | 114 / 111 | 4.58 / 4.09 |
| MotionTrack | 72.73 / 72.86 | 69.67 / 69.92 | 77.53 / 77.66 | 80.40 / 79.94 | **55** / **56** | 4.48 / 3.54 |
| Hybrid-SORT | 66.20 / 66.41 | 65.48 / 66.41 | 60.33 / 59.22 | 70.04 / 70.54 | 144 / 145 | 6.02 / 6.29 |
| SFSORT | 70.34 / 70.44 | 65.05 / 65.73 | 77.83 / 77.04 | 72.98 / 72.74 | 155 / 149 | **1.28** / **0.50** |
| BoostTrack | 61.74 / 62.89 | 62.76 / 64.28 | 44.14 / 46.49 | 63.36 / 64.84 | 209 / 188 | 5.23 / 5.32 |
| COTracker | 66.54 / 67.12 | 64.93 / 65.70 | 75.43 / 76.27 | 78.53 / 79.77 | 123 / 138 | 1.57 / 1.52 |
| SparseTrack | 74.87 / 75.75 | 68.97 / 70.66 | **84.30** / **84.44** | 75.87 / 77.32 | 120 / 112 | 3.12 / 2.28 |
| FastTracker | 69.01 / 68.47 | 67.21 / 66.47 | 74.98 / 74.21 | 78.34 / 77.44 | 79 / 87 | 2.69 / 2.36 |
| SU-T | 69.50 / 70.07 | 68.60 / 69.08 | 68.30 / 69.62 | 75.43 / 76.08 | 88 / 94 | 14.03 / 12.71 |
| TrackSSM | 76.40 / 75.67 | 73.33 / 73.10 | 83.26 / 81.61 | 79.50 / 78.74 | 160 / 174 | 8.12 / 7.40 |
| CHTracker | 71.41 / 72.33 | 65.67 / 67.06 | 81.23 / 81.74 | 72.61 / 74.00 | 170 / 153 | 4.65 / 4.72 |
| Deep SORT † | 66.53 / 66.52 | 63.29 / 62.52 | 73.45 / 75.28 | 71.48 / 71.12 | 180 / 183 | 223.49 / 235.31 |
| BoT-SORT † | 72.83 / 73.18 | 72.51 / 72.55 | 71.25 / 72.58 | 77.46 / 77.84 | 88 / 78 | 268.72 / 284.45 |
| StrongSORT † | 61.08 / 61.66 | 63.99 / 63.98 | 37.43 / 40.50 | 62.38 / 62.79 | 230 / 227 | 288.23 / 276.37 |
| StrongSORT++ † | 59.94 / 60.53 | 63.10 / 63.14 | 33.30 / 36.65 | 61.83 / 62.82 | 206 / 196 | 301.83 / 293.03 |
| Deep OC-SORT † | 70.24 / 70.93 | 68.65 / 69.10 | 70.90 / 72.71 | 73.57 / 74.14 | 134 / 147 | 226.21 / 224.49 |
| ConfTrack † | 66.91 / 66.63 | 62.28 / 61.92 | 74.62 / 74.31 | 70.99 / 70.47 | 198 / 212 | 197.78 / 202.61 |
| Hybrid-SORT + ReID † | 70.01 / 69.89 | 71.79 / 71.12 | 63.33 / 63.91 | 76.94 / 75.86 | 155 / 169 | 240.44 / 240.19 |
| BoostTrack + ReID † | 61.74 / 62.77 | 63.23 / 64.16 | 43.23 / 45.96 | 63.54 / 64.73 | 248 / 222 | 231.86 / 227.20 |
| COTracker + ReID † | 64.49 / 64.89 | 63.55 / 64.63 | 69.79 / 69.30 | 77.41 / 78.12 | 85 / 85 | 209.45 / 212.63 |
| TrackTrack † | 71.45 / 71.79 | 66.46 / 66.89 | 79.00 / 79.47 | 75.72 / 75.96 | 114 / 102 | 226.89 / 227.12 |
| SRITrack † | 70.09 / 69.19 | 66.09 / 64.89 | 75.64 / 75.21 | 75.86 / 74.71 | 129 / 129 | 244.79 / 252.76 |
| CHTracker + ReID † | 71.37 / 72.25 | 65.62 / 66.92 | 81.20 / 81.74 | 72.60 / 73.86 | 173 / 155 | 217.41 / 211.17 |
| **NAHCTrack** | **76.60** / **76.46** | **75.82** / **75.69** | 79.91 / 79.83 | **82.89** / **82.41** | 67 / 69 | 36.26 / 36.13 |
| NAHCTrack − ByteTrack | +9.00 / +8.80 | +10.03 / +9.58 | +7.53 / +7.64 | +5.88 / +5.56 | −35 / −26 | +31.90 / +31.98 |

Accuracy metrics are percentages; IDSW is a count and time is ms/frame. Bold values are best within each detector setting, including ties. The last row gives NAHCTrack − ByteTrack. Timing excludes detection, decoding and display, includes ReID where used, and includes offline processing for StrongSORT++. Percentage metrics are equally averaged over four views per dataset; IDSW is summed. See the [CSV](results/tracker_comparison.csv) and [evaluation protocol](docs/evaluation.md).

The [results guide](docs/results.md) also covers component ablation and parameter sensitivity. These views also informed parameter development.

## Datasets

The experiments use subsets of two public datasets. The evaluated RoundaboutHD subset is available as [Release assets](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1), with original JPEG frames, annotations, frame mappings and detection caches. It retains the source dataset’s MIT terms and attribution. Obtain UA-DETRAC from its provider; UA-DETRAC data are not redistributed here.

<a href="assets/datasets.png"><img src="assets/datasets.png" alt="Four UA-DETRAC sequences and four RoundaboutHD views with ground-truth boxes" width="100%"></a>

Top row, left to right: MVI_39851, MVI_40131, MVI_40992 and MVI_63553. Bottom row: cam01–cam04. Yellow boxes mark ground-truth vehicles; insets enlarge small targets.

| Dataset and source | Subset used | Processing |
|:--|:--|:--|
| [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) | MVI_39851, MVI_40131, MVI_40992 and MVI_63553; 6,630 frames | Evaluate cars, retaining occluded/truncated boxes and frames with no targets. |
| [RoundaboutHD](https://github.com/siri-rouser/RoundaboutHD) · [data archive](https://doi.org/10.15125/BATH-01574) | Four cameras; original zero-based frames 7200–8999 per camera, renumbered locally; 7,200 frames | Apply parking-region exclusions with valid-GT protection **during evaluation only**; tracking receives the full detections. |

Detector input is directly resized to 640 × 640, and predicted boxes are mapped back to the original resolution. The [evaluation protocol](docs/evaluation.md) gives the exact parking-region rules and metric aggregation.

## Qualitative comparisons

Each group retains **ByteTrack above NAHCTrack**, with eight columns and identical panel sizes: four UA-DETRAC panels with original CDFF-DETR on the left and four RoundaboutHD panels with pruned CDFF-DETR on the right. Click any figure to inspect the full-resolution labels.

### Identity through occlusion

<a href="assets/qualitative-identity.png"><img src="assets/qualitative-identity.png" alt="Eight-column ByteTrack and NAHCTrack identity comparison across occlusion" width="100%"></a>

The four MVI_40992 frames show ByteTrack IDs **6 → 5 → 6 → 6**, while NAHCTrack keeps ID 6. In cam03, ByteTrack shows **91 → 91 → unmatched → 101**, while NAHCTrack keeps ID 63. Cyan boxes retain the first displayed ID, red boxes mark an ID change, and dashed yellow boxes mark unmatched ground truth.

### Track continuity

<a href="assets/qualitative-continuity.png"><img src="assets/qualitative-continuity.png" alt="Eight vehicle intervals comparing ByteTrack and NAHCTrack matched-frame coverage" width="100%"></a>

Each column follows one vehicle over its selected visible interval; the header gives the displayed final frame. NAHCTrack gains **11–20 matched frames in seven cases**, with a tie at 115/116 frames in MVI_39851. In cam02, coverage rises from **262/280 to 280/280 frames**. Blue trails connect consecutive matched frames with the same predicted ID, so gaps remain visible.

### Where matches are missed

<a href="assets/qualitative-missmaps.png"><img src="assets/qualitative-missmaps.png" alt="Eight sequence windows comparing spatial miss rates for ByteTrack and NAHCTrack" width="100%"></a>

Each column shows a sequence and the frame window printed above it. Yellow to red encodes the cell-wise miss rate on a 32 × 18 grid; cells with fewer than five ground-truth observations remain uncolored. FN/GT labels count observations over the full window. Across the four displayed windows per dataset, misses fall from **502 to 228 on UA-DETRAC** and from **456 to 331 on RoundaboutHD**. MVI_63521 is an additional qualitative case; it is not one of the four UA-DETRAC sequences used in the benchmark tables.

## Installation

Python 3.10 or later:

```bash
git clone --depth 1 https://github.com/judezhu408/NAHCTrack.git
cd NAHCTrack
python -m pip install -e .
python -m nahctrack demo --output runs/demo
```

The synthetic demo runs without a detector. See [reproduction](docs/reproducibility.md) for the tested dependencies and experiment setup.

## Tracking

```python
import numpy as np
from nahctrack import NAHCTrack

tracker = NAHCTrack(frame_rate=25)
# x1, y1, x2, y2, confidence, class_id in original-image pixels.
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# x1, y1, x2, y2, track_id, confidence, class_id, detection_index.
```

Call `update` once per frame, including empty frames. Select the target classes before association and reset the tracker between videos. A matched `ByteTrack` baseline and all eight component configurations use the same interface; see the [API](docs/api.md).

To track detections stored in CSV:

```bash
python -m nahctrack track --detections examples/detections.csv --output runs/tracks.txt --height 540 --width 960 --frame-rate 30 --num-frames 180
```

## CDFF-DETR detectors

The original **RoundaboutHD CDFF-DETR detector, 12,310,280 parameters**, is available as an [FP32 ONNX model](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx). It includes the trained weights and inference graph, with 640 × 640 input and batch size one. UA-DETRAC and pruned detector weights are not distributed.

Download the model to `weights/`, then run:

```bash
python -m pip install -e ".[detector]"
python examples/track_video.py --weights weights/cdff_detr_roundhd.onnx --dataset roundhd --source input.mp4 --frame-rate 15 --output runs/tracks.txt
```

Use the [RoundaboutHD reproduction guide](docs/roundabout_reproduction.md) to download the evaluated subset and run both trackers with the paper's evaluation protocol. See the [detector guide](docs/detectors.md) for preprocessing, classes and runtime providers. Other detectors can supply detection arrays or CSV files through the same tracker interface.

## LAMP + DepGraph pruning

[LAMP](https://openreview.net/forum?id=H6ATjJ0TKdf) provides layer-adaptive importance scoring; [DepGraph](https://openaccess.thecvf.com/content/CVPR2023/html/Fang_DepGraph_Towards_Any_Structural_Pruning_CVPR_2023_paper.html) coordinates structural changes across dependent layers. A small [PyTorch example](examples/prune_lamp_depgraph.py) demonstrates their combination using [Torch-Pruning](https://github.com/VainF/Torch-Pruning).

```bash
python -m pip install -e ".[pruning]"
python examples/prune_lamp_depgraph.py
```

The [pruning guide](docs/pruning.md) explains the method and links the original papers. The example uses a small residual network; it does not contain CDFF-DETR layer selections or its pruning recipe. Pruned detector weights are not distributed.

## Development and citation

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The code accompanies the NAHCTrack manuscript. Publication metadata and a paper link will be added when available. Use **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking** when referring to this implementation.

The implementation builds on [ByteTrack](https://github.com/FoundationVision/ByteTrack) and [BoxMOT](https://github.com/mikel-brostrom/boxmot). Code is distributed under [AGPL-3.0](LICENSE); retained upstream licenses are listed in [third-party notices](THIRD_PARTY_NOTICES.md). Legacy `chart` imports and `chart-mot` commands remain available.
