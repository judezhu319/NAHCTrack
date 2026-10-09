# Detector compression

[README](../README.md) · [Evaluation](evaluation.md) · [Deployment](deployment.md) · [Detector comparison CSV](../results/detector_comparison.csv) · [Compression CSV](../results/detector_compression.csv)

The v31 experiments use original and compressed CDFF-DETR checkpoints as fixed inputs to tracking. The detector comparison also includes YOLOv8s, YOLO11s and RT-DETR-R18 as accuracy–cost references. Compression reduces detector cost; CIAN and HC-IoU operate on the resulting boxes. Detector weights and the training/compression pipeline are outside this tracker release.

## Layer profile and coupled removal

<img src="../assets/pruning.png" alt="Output-channel profile of 149 aligned UA-DETRAC detector layers before and after pruning" width="100%">

For the UA-DETRAC checkpoints, **41 of 149 aligned convolutional and linear layers lose output channels**, while 108 retain their width. The reduced layers comprise 13 backbone layers, 24 layers in RepC3 blocks and four in ScalSeq. The decoder remains unchanged.

Layer-adaptive magnitude pruning normalizes sorted nonnegative importance values within each layer:

$$
s_1\leq\cdots\leq s_n,\qquad
\ell_i=\frac{s_i}{\sum_{j\geq i}s_j}.
$$

A global threshold on these scores yields different sparsity levels across layers. Dependency-aware removal jointly removes channels coupled through residual connections, normalization and concatenation. The compressed network is then fine-tuned.

| Representative layer | Original width | Compressed width |
|:--|--:|--:|
| Input convolution | 64 | 32 |
| Shallow MLP | 256 | 40 |
| Middle MLP | 512 | 40 |
| Deep MLP | 1024 | 40 |
| RepC3 projection | 128 | 40 |
| ScalSeq projection | 128 | 40 |

The RoundaboutHD checkpoint pair also differs in its `Faster_Block`/`CGLU` configuration. Its measured changes therefore combine that architectural difference with pruning; they do not isolate channel removal alone. The 149-layer profile describes the UA-DETRAC pair.

## Measured detector results

Each dataset has five detector checkpoints and seven measured quantities. The tables reproduce the v31 detector comparison; the [comparison CSV](../results/detector_comparison.csv) retains the unrounded source values.

### UA-DETRAC

| Detector | Parameters, M | Operations, G | Weights, MiB | AP50, % | AP, % | Detector time, ms | Detector rate, FPS |
|:--|--:|--:|--:|--:|--:|--:|--:|
| YOLOv8s | 11.13 | 28.44 | 21.50 | 98.41 | 87.21 | 26.61 | 37.6 |
| YOLO11s | 9.41 | 21.31 | 18.33 | 97.56 | 86.49 | 26.91 | 37.2 |
| RT-DETR-R18 | 19.88 | 56.95 | 38.63 | 98.04 | 85.75 | 35.18 | 28.4 |
| CDFF-DETR | 12.24 | 58.34 | 23.88 | 97.89 | 85.45 | 39.27 | 25.5 |
| **CDFF-DETR (pruned)** | 8.82 | 39.71 | 17.35 | 97.57 | 85.72 | 35.43 | 28.2 |

### RoundaboutHD

| Detector | Parameters, M | Operations, G | Weights, MiB | AP50, % | AP, % | Detector time, ms | Detector rate, FPS |
|:--|--:|--:|--:|--:|--:|--:|--:|
| YOLOv8s | 11.13 | 28.44 | 21.46 | 91.09 | 73.26 | 19.10 | 52.4 |
| YOLO11s | 9.41 | 21.31 | 18.28 | 92.56 | 80.09 | 19.68 | 50.8 |
| RT-DETR-R18 | 19.88 | 56.95 | 38.59 | 91.54 | 81.66 | 23.87 | 41.9 |
| CDFF-DETR | 10.85 | 55.03 | 21.17 | 92.69 | 83.89 | 31.14 | 32.1 |
| **CDFF-DETR (pruned)** | 8.94 | 40.78 | 17.49 | 91.98 | 83.38 | 23.93 | 41.8 |

YOLOv8s and YOLO11s have lower operation counts and detector latency than the CDFF-DETR pair on both datasets. Pruned CDFF-DETR has the fewest parameters and smallest checkpoint in each dataset; on RoundaboutHD it also has higher AP than RT-DETR-R18 (83.38% versus 81.66%). Compression gains below use unpruned CDFF-DETR as their baseline.

### Changes from the unpruned detector

| Quantity | UA original | UA compressed | Change | Round original | Round compressed | Change |
|:--|--:|--:|--:|--:|--:|--:|
| Parameters, millions | 12.24 | 8.82 | −27.9% | 10.85 | 8.94 | −17.7% |
| Operations, billions | 58.34 | 39.71 | −31.9% | 55.03 | 40.78 | −25.9% |
| Checkpoint size, MiB | 23.88 | 17.35 | −27.3% | 21.17 | 17.49 | −17.4% |
| AP50, % | 97.89 | 97.57 | −0.32 pp | 92.69 | 91.98 | −0.71 pp |
| AP, % | 85.45 | 85.72 | +0.27 pp | 83.89 | 83.38 | −0.50 pp |
| Detector time, ms | 39.27 | 35.43 | −9.8% | 31.14 | 23.93 | −23.2% |
| Detector rate, FPS | 25.5 | 28.2 | +10.8% | 32.1 | 41.8 | +30.1% |

Changes are computed from unrounded values, with relative percentages for cost and rate and percentage-point differences for AP50/AP. In particular, RoundaboutHD AP changes from 83.8864625% to 83.3835328%, giving −0.5029297 points, rounded to −0.50. Subtracting the displayed two-decimal entries would instead give −0.51. The [compression CSV](../results/detector_compression.csv) preserves the reported changes and their units.

## Accuracy, resource and timing protocol

Parameters refer to fused models. Operations are twice the THOP multiply–accumulate count at `640 × 640` input for the operators supported by that profiler. Checkpoint size is file size, not runtime memory consumption.

AP50 integrates the precision–recall curve after confidence-ranked, one-to-one detection matching at IoU `0.5`. AP averages localization thresholds `0.50, 0.55, …, 0.95`, with class averaging. UA-DETRAC values are the checkpoints' saved four-class validation results. RoundaboutHD averages car and truck AP on 3,600 validation images containing 49,531 car and 8,331 truck annotations. These detection scores have a different class and sample scope from car-only tracking.

AP retains each detector family's native validation preprocessing. On RoundaboutHD, YOLO resizes to `640 × 360` and pads to `672 × 384`, while DETR stretches the image to `640 × 640`. Original and pruned CDFF-DETR share the same validation preprocessing within each dataset. **Resource and timing measurements use `640 × 640` input for every detector**; the cross-family AP comparison therefore does not impose an identical validation input shape.

All detector timings use the AMD Ryzen 7 6800H/Radeon RX 6800S workstation, ONNX Runtime DirectML, FP32 and batch one. Time includes preprocessing, network execution and detection postprocessing; it excludes decoding, tracking, rendering and disk writes. Each detector–dataset pair has **240 timed observations**, from four 20-frame clips repeated three times. Clip locations match those listed in the [workstation timing protocol](evaluation.md#workstation-timing).

UA-DETRAC uses the detection components of the earlier ByteTrack benchmark, with three untimed detector passes per clip after tracker initialization. RoundaboutHD uses a separate detector-only benchmark, with 30 untimed detection passes per clip and one detector engine loaded at a time. These historical measurements differ from the later paired tracking-pipeline batches, which can have different co-resident engines and warm-up schedules. The v31 detector table uses this historical multi-model benchmark consistently across all five detectors; the complete detection-plus-tracking tables retain their own measured values. Detector time here should not be substituted for a component of those later pipeline runs.

Detector rate is `1000 / mean detector time in ms`, calculated before rounding. It describes serial detection throughput, not complete CHART throughput with tracking, decoding and display, and not the reciprocal of single-frame latency under overlapped execution.

Compression reduces measured detector latency by 9.8% and 23.2%, with AP changes of +0.27 and −0.50 points. With these compressed detections, CHART still improves HOTA over ByteTrack by 2.85 points on UA-DETRAC and 2.78 points on RoundaboutHD. See the [paired tracking results](evaluation.md#main-comparison) and the [component ablation](ablation.md).
