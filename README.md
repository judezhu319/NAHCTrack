# NAHCTrack

**Roadside vehicle tracking with noise-adaptive estimation and history-calibrated association.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Method](docs/method.md) · [Detectors](docs/detectors.md) · [Pruning](docs/pruning.md) · [RoundaboutHD reproduction](docs/roundabout_reproduction.md) · [Results](docs/results.md) · [API](docs/api.md)

NAHCTrack extends ByteTrack to track vehicles through occlusion and changes in apparent size without an appearance network. **CIAN** adapts Kalman noise to prediction errors and detection confidence. **HC-IoU** compares each candidate detection with the track’s recent position and scale history before assigning an identity.

**Reproduce the RoundaboutHD result.** On the same original CDFF-DETR detections, ByteTrack scores **68.80 HOTA / 79.32 IDF1 / 58 ID switches** and NAHCTrack scores **77.79 / 84.63 / 38**. The download contains detections and annotations for replay. The original detector and camera images also support fresh inference. [Reproduction guide](docs/roundabout_reproduction.md)

[Original RoundaboutHD model](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) · [RoundaboutHD data downloads](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1)

## Method overview

<a href="assets/overview.png"><img src="assets/overview.png" alt="Detector compression, noise-adaptive and history-calibrated tracking, and edge deployment" width="100%"></a>

CIAN scales the process noise using the last stored normalized innovation and the observation noise using the confidence of the current detection. HC-IoU projects the candidate box back to earlier frames along the track’s position and scale trends. The resulting geometric evidence can correct which track receives a high-confidence detection, recover a lost track or continue an active track with a low-confidence detection. [Method and equations](docs/method.md)

## Key results

<a href="assets/comparison.png"><img src="assets/comparison.png" alt="IDSW, HOTA and IDF1 for 23 configurations in four half-sequence evaluation settings" width="100%"></a>

The red open star denotes NAHCTrack. Hollow markers omit ReID and filled markers use it. Dashed arrows connect ByteTrack to NAHCTrack. The top row shows UA-DETRAC and the bottom row RoundaboutHD, with original/pruned CDFF-DETR in the left/right columns. Axis-side symbols project the same measurements. The UA-DETRAC panels focus on the dense result range; C-TWiX and SUSHI values outside that range remain in the complete tables below. The shaded region has no fewer switches and no higher HOTA or IDF1 than NAHCTrack.

Across the four settings, NAHCTrack improves HOTA by **6.22–8.99 percentage points** and IDF1 by **2.93–5.31 points** over ByteTrack. Summed across the four settings, ID switches decrease from **114 to 77**. With the pruned detector on UA-DETRAC, NAHCTrack leads in HOTA, AssA and IDF1. With the original detector on RoundaboutHD, it leads in AssA and IDF1. Tracking takes about **13.2 ms/frame** on UA-DETRAC and **36.2 ms/frame** on RoundaboutHD. The high-confidence history checks account for most of the extra time over ByteTrack. [Component ablation](docs/results.md)

## Benchmark tables

Tables 3 and 4 compare **22 trackers and NAHCTrack**. Each cell gives the **original / pruned CDFF-DETR** results. † marks methods that use ReID and ‡ marks offline sequence association. CATrack was reproduced from the authors’ method description. Bold values are best within each detector setting, including ties.

### UA-DETRAC

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| **ByteTrack** | 76.25 / 78.45 | 76.81 / 79.50 | 84.61 / 86.89 | 91.62 / 93.52 | 5 / 1 | 2.11 / 1.95 |
| OC-SORT | 83.44 / 84.06 | 83.62 / 84.24 | 92.46 / 92.62 | 95.26 / 95.39 | 6 / 2 | 2.10 / 2.17 |
| MotionTrack | 79.00 / 80.87 | 77.76 / 79.32 | 88.40 / 90.56 | 90.17 / 90.94 | **1** / 1 | 2.62 / 2.19 |
| Hybrid-SORT | 80.72 / 82.88 | 81.66 / 83.17 | 87.97 / 90.85 | 93.09 / 94.64 | 11 / 4 | 2.82 / 2.77 |
| COTracker | 75.41 / 76.89 | 76.39 / 78.17 | 87.45 / 88.40 | 92.98 / 94.06 | 2 / 5 | **0.90** / **0.86** |
| ScoreMOT | 81.21 / 83.29 | 81.38 / 83.47 | 90.07 / 92.16 | 94.19 / 95.29 | 6 / 5 | 1.32 / 1.00 |
| SparseTrack | 81.52 / 84.26 | 81.79 / 84.79 | 90.58 / 92.99 | 94.30 / 96.33 | 4 / 1 | 1.53 / 1.47 |
| C-TWiX | 81.73 / 81.65 | 80.09 / 78.84 | 92.36 / **93.20** | 93.08 / 91.14 | 166 / 122 | 18.09 / 30.81 |
| SORT-PF | 74.47 / 75.29 | 74.28 / 75.71 | 87.22 / 87.35 | 91.39 / 92.81 | 16 / 6 | 458.60 / 394.62 |
| PuTR | 81.93 / 83.53 | 82.49 / 83.72 | 89.95 / 91.83 | 94.93 / 95.16 | 2 / 2 | 263.84 / 130.87 |
| CHTracker | 82.54 / 83.55 | 82.80 / 83.42 | 91.26 / 92.34 | 94.90 / 94.78 | 12 / 10 | 2.39 / 2.13 |
| SU-T | 80.68 / 82.68 | 80.89 / 82.91 | 88.69 / 90.58 | 93.44 / 94.48 | 4 / 2 | 5.68 / 5.44 |
| TrackSSM | 81.54 / 83.81 | 81.73 / 84.28 | 89.91 / 91.75 | 94.09 / 95.72 | 24 / 22 | 6.82 / 6.67 |
| StrongSORT † | 76.87 / 80.86 | 78.86 / 80.42 | 80.07 / 89.21 | 88.43 / 91.96 | 33 / 29 | 99.04 / 100.31 |
| SUSHI † ‡ | 75.82 / 77.06 | 69.69 / 71.38 | 92.81 / 92.96 | 81.67 / 82.56 | 32 / 28 | 93.84 / 91.52 |
| Deep OC-SORT † | **83.64** / 84.24 | **83.68** / 84.58 | **92.93** / 92.63 | 95.20 / 95.84 | 14 / 7 | 95.12 / 91.32 |
| ConfTrack † | 79.25 / 80.77 | 80.12 / 81.04 | 91.48 / 92.45 | **95.54** / 95.32 | 13 / 11 | 90.20 / 90.01 |
| DiffMOT † | 81.92 / 83.73 | 82.29 / 84.06 | 90.29 / 91.93 | 94.47 / 95.69 | 6 / 3 | 102.88 / 101.63 |
| BUSCA † | 76.28 / 78.43 | 77.02 / 79.50 | 84.87 / 86.99 | 91.90 / 93.57 | 3 / **0** | 508.22 / 538.98 |
| CATrack † | 81.34 / 83.32 | 81.92 / 83.79 | 89.28 / 91.12 | 93.58 / 95.31 | 14 / 5 | 83.93 / 63.75 |
| TrackTrack † | 80.31 / 82.11 | 80.94 / 82.30 | 87.75 / 89.92 | 93.77 / 94.14 | **1** / 3 | 97.36 / 90.02 |
| SRITrack † | 79.83 / 81.50 | 77.99 / 79.10 | 90.80 / 92.86 | 89.71 / 90.29 | 8 / 7 | 91.80 / 88.47 |
| **NAHCTrack** | 83.02 / **84.67** | 83.27 / **85.31** | 92.06 / 92.86 | 95.24 / **96.45** | 2 / **0** | 13.14 / 13.22 |
| NAHCTrack − ByteTrack | +6.77 / +6.22 | +6.45 / +5.82 | +7.45 / +5.97 | +3.63 / +2.93 | −3 / −1 | +11.03 / +11.27 |

### RoundaboutHD

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| **ByteTrack** | 68.80 / 68.06 | 67.37 / 67.57 | 74.00 / 70.65 | 79.32 / 77.69 | 58 / 50 | 4.36 / 4.15 |
| OC-SORT | 76.37 / 75.85 | 75.36 / 73.40 | 79.82 / 81.43 | 80.89 / 79.85 | 56 / 62 | 4.58 / 4.09 |
| MotionTrack | 73.06 / 73.53 | 69.61 / 70.86 | 78.06 / 77.81 | 80.97 / 80.89 | **32** / **30** | 4.48 / 3.54 |
| Hybrid-SORT | 68.49 / 68.28 | 69.14 / 69.64 | 62.22 / 59.98 | 73.30 / 72.91 | 76 / 71 | 6.02 / 6.29 |
| COTracker | 67.53 / 68.28 | 66.46 / 68.18 | 76.65 / 76.26 | 81.14 / 82.42 | 62 / 69 | **1.57** / **1.52** |
| ScoreMOT | 75.51 / 74.58 | 73.51 / 73.82 | 78.61 / 74.94 | 80.66 / 79.29 | 54 / 55 | 2.31 / 3.34 |
| SparseTrack | 77.44 / **78.59** | 72.92 / 74.84 | 85.36 / **85.87** | 79.90 / 81.30 | 60 / 55 | 3.12 / 2.28 |
| C-TWiX | 77.39 / 78.17 | 76.50 / **77.36** | 81.09 / 82.09 | 82.82 / **83.33** | 88 / 78 | 29.35 / 21.08 |
| SORT-PF | 69.00 / 69.09 | 68.00 / 67.56 | 73.37 / 74.90 | 76.40 / 77.41 | 73 / 70 | 2707.91 / 2657.91 |
| PuTR | 72.33 / 72.44 | 70.23 / 70.22 | 74.91 / 75.33 | 78.06 / 78.15 | 54 / 56 | 323.63 / 674.34 |
| CHTracker | 74.74 / 75.52 | 70.70 / 72.00 | 82.86 / 83.14 | 78.17 / 79.18 | 86 / 78 | 4.65 / 4.72 |
| SU-T | 70.94 / 71.52 | 70.78 / 71.40 | 69.29 / 70.29 | 77.87 / 78.31 | 51 / 47 | 14.03 / 12.71 |
| TrackSSM | **78.62** / 77.00 | 75.98 / 75.75 | **85.44** / 81.16 | 82.22 / 80.45 | 84 / 87 | 8.12 / 7.40 |
| StrongSORT † | 63.12 / 63.74 | 68.00 / 68.42 | 38.64 / 40.35 | 65.90 / 66.41 | 120 / 107 | 288.23 / 276.37 |
| SUSHI † ‡ | 67.39 / 68.41 | 61.28 / 62.56 | 74.53 / 76.04 | 70.01 / 70.78 | 77 / 79 | 228.27 / 220.37 |
| Deep OC-SORT † | 73.42 / 73.43 | 73.50 / 72.82 | 73.49 / 74.59 | 78.35 / 78.04 | 68 / 81 | 226.21 / 224.49 |
| ConfTrack † | 69.66 / 68.75 | 66.61 / 66.81 | 75.88 / 72.27 | 76.22 / 74.57 | 105 / 111 | 197.78 / 202.61 |
| DiffMOT † | 74.70 / 73.63 | 73.80 / 73.63 | 76.83 / 73.53 | 81.41 / 79.79 | 46 / 45 | 238.73 / 224.40 |
| BUSCA † | 69.05 / 68.51 | 67.80 / 68.56 | 73.99 / 70.57 | 80.02 / 79.09 | 39 / 38 | 158.00 / 134.11 |
| CATrack † | 70.20 / 69.84 | 70.63 / 70.38 | 66.32 / 65.27 | 75.09 / 74.27 | 81 / 78 | 222.63 / 225.64 |
| TrackTrack † | 73.65 / 74.07 | 70.57 / 71.26 | 78.58 / 79.16 | 80.02 / 80.47 | 52 / 46 | 226.89 / 227.12 |
| SRITrack † | 71.58 / 70.09 | 68.02 / 67.34 | 76.80 / 73.63 | 78.40 / 75.58 | 55 / 58 | 244.79 / 252.76 |
| **NAHCTrack** | 77.79 / 76.87 | **77.00** / 76.54 | 81.53 / 79.51 | **84.63** / 82.94 | 38 / 37 | 36.26 / 36.13 |
| NAHCTrack − ByteTrack | +8.99 / +8.81 | +9.64 / +8.97 | +7.54 / +8.87 | +5.31 / +5.25 | −20 / −13 | +31.90 / +31.98 |

Accuracy metrics are percentages, IDSW is a count and time is ms/frame. The last row uses unrounded NAHCTrack − ByteTrack differences from the manuscript. Accuracy uses the selected half-sequences. Timing retains completed measurements of the same configurations, weighted by the actual frame counts of their measurement segments. It includes applicable appearance extraction, motion inference, association, state updates and output formatting. SUSHI includes amortized full-sequence offline processing. Detection, initialization, warm-up, evaluation and file I/O are excluded. See the [92-row CSV](results/tracker_comparison.csv) and [evaluation protocol](docs/evaluation.md).

On the second halves of four **MOT20** pedestrian sequences, NAHCTrack improves HOTA from **68.04 to 69.47** and reduces ID switches from **1,100 to 1,056** relative to ByteTrack. Its tracking time rises from 45.84 to 1,165.37 ms/frame on this dense pedestrian benchmark. [MOT20 results and ablations](docs/results.md)

LAMP and DepGraph pruning reduce CDFF-DETR’s parameter count by **27.6%** and computation by **27.9%**. On a Jetson running the pruned detector in TensorRT FP16, overlapping GPU inference with CPU processing increases the display rate of a 1280 × 720 video from **11.25 to 21.34 fps**. Mean latency from reading a frame to displaying it increases from **87.39 to 98.36 ms**. [Experimental tables](results/README.md)

## Datasets

Tracking accuracy uses the following selected halves of eight scenes. Every scene starts with empty tracker state. Dataset sources and exact intervals are listed below.

<a href="assets/datasets.png"><img src="assets/datasets.png" alt="MVI_40772, MVI_40131, MVI_40992, MVI_63553 and four RoundaboutHD cameras" width="100%"></a>

Top row, left to right, MVI_40772, MVI_40131, MVI_40992 and MVI_63553. Bottom row, cam01–cam04. Yellow boxes mark ground-truth vehicles, with insets for small targets.

| Dataset and source | Tracking accuracy subset | Processing |
|:--|:--|:--|
| UA-DETRAC | One-based source frames MVI_40772 **601–1200**, MVI_40131 **1–822**, MVI_40992 **1–1080**, MVI_63553 **1–702**. **3,204 frames**, 24,133 boxes and 199 vehicle identities. | Evaluate cars, retaining occluded and truncated targets and empty frames. Native 960 × 540 at 25 fps. |
| [RoundaboutHD official archive](https://doi.org/10.15125/BATH-01574) | cam01–cam04, zero-based source frames **8100–8999** per camera. **3,600 frames**, 25,416 valid boxes and 133 vehicle identities across four independent camera sequences. | Evaluate four vehicle classes together. Native 3840 × 2160 at 15 fps. The parking-region filter preserves predictions that match valid ground truth. |

Detector input is resized directly to 640 × 640, and predicted boxes are mapped back to original pixels. The RoundaboutHD subset contains 1,800 frames per camera. The script selects bundle frames **901–1800**, renumbers them **1–900** and starts each tracker empty. The subset retains the dataset authors’ MIT license and attribution. [Download the subset](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1) · [Evaluation protocol](docs/evaluation.md)

## Qualitative comparisons

Each group retains **ByteTrack above NAHCTrack**, with eight equal-size panels per row. All three figures use original CDFF-DETR for UA-DETRAC and pruned CDFF-DETR for RoundaboutHD. Click a figure for full-resolution labels.

### Identity through occlusion

<a href="assets/qualitative-identity.png"><img src="assets/qualitative-identity.png" alt="ByteTrack and NAHCTrack identities through two occlusion events" width="100%"></a>

In MVI_40992, ByteTrack displays IDs **6 → 5 → 6 → 6**, while NAHCTrack keeps ID 6. In cam03, ByteTrack displays **35 → 35 → unmatched → 45**, while NAHCTrack keeps ID 29. Cyan boxes retain the first displayed ID, red boxes indicate an ID change and dashed yellow boxes mark unmatched ground truth.

### Track continuity

<a href="assets/qualitative-continuity.png"><img src="assets/qualitative-continuity.png" alt="Eight selected vehicles and their accumulated matched-frame coverage" width="100%"></a>

Each column shows one vehicle’s complete annotated trajectory within the test segment. Coverage counts each matched frame once, even if the predicted ID changes. NAHCTrack covers more frames than ByteTrack for all eight vehicles, including **291/323 → 322/323** frames in cam03 and **201/221 → 221/221** in cam04. Gray lines show the annotated path and cyan lines its matched portions. Across all five trackers in the paper, NAHCTrack has the highest coverage outright for seven of the eight vehicles.

### Where matches are missed

<a href="assets/qualitative-missmaps.png"><img src="assets/qualitative-missmaps.png" alt="Spatial miss rates over the complete selected test half of each scene" width="100%"></a>

Cell colors show the fraction of missed ground-truth observations (FN/GT) on a 32 × 18 grid over each complete test segment. Cells with fewer than five observations remain uncolored. Across the two rows shown, NAHCTrack has fewer misses than ByteTrack in **seven of eight scenes**. For example, cam03 drops from **343/7,638 to 147/7,638**, while MVI_40131 increases from **362/7,272 to 365/7,272**. In the paper’s five-tracker comparison, NAHCTrack records the fewest misses in six whole scenes and in the shared red-boxed regions of all eight. [Counts for all eight scenes](docs/results.md)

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

This repository accompanies *NAHCTrack: Roadside vehicle tracking with noise-adaptive estimation and history-calibrated association*.

The implementation builds on [ByteTrack](https://github.com/FoundationVision/ByteTrack) and [BoxMOT](https://github.com/mikel-brostrom/boxmot). Code is distributed under [AGPL-3.0](LICENSE); retained upstream licenses are listed in [third-party notices](THIRD_PARTY_NOTICES.md). Legacy `chart` imports and `chart-mot` commands remain available.
