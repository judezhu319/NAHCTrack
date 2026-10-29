# Detector compression

[README](../README.md) · [Evaluation](evaluation.md) · [Deployment](deployment.md) · [Detector comparison CSV](../results/detector_comparison.csv) · [Compression CSV](../results/detector_compression.csv)

NAHCTrack uses original and pruned CDFF-DETR detections to test whether noise adaptation and history-calibrated association remain effective after detector compression. On UA-DETRAC, pruning reduces measured detector time from **30.91 to 27.45 ms** while AP changes from **85.45% to 85.72%**. The detector weights and training/pruning pipeline are outside this tracker release.

## Layer profile and coupled removal

<img src="../assets/pruning.png" alt="Output-channel profile of 149 aligned UA-DETRAC detector layers before and after pruning" width="100%">

For the UA-DETRAC checkpoint pair, **41 of 149 aligned convolutional and linear layers lose output channels**, while 108 retain their width. The reduced layers comprise 13 backbone layers, 24 layers in RepC3 blocks and four in ScalSeq. The decoder remains unchanged.

Layer-adaptive magnitude pruning ranks channels using squared-weight importance. Within a pruning group, the sorted nonnegative importance values are normalized by the remaining importance:

$$
I_1\leq\cdots\leq I_n,\qquad
\ell_i=\frac{I_i}{\sum_{j\geq i}I_j}.
$$

A global threshold yields different sparsity levels across groups. Dependency-aware removal jointly removes channels coupled through residual connections, normalization and concatenation. The compressed network is then fine-tuned.

| Representative layer | Original width | Pruned width |
|:--|--:|--:|
| Input convolution | 64 | 32 |
| Shallow MLP | 256 | 40 |
| Middle MLP | 512 | 40 |
| Deep MLP | 1024 | 40 |
| RepC3 projection | 128 | 40 |
| ScalSeq projection | 128 | 40 |

The 149-layer profile describes the UA-DETRAC pair. The RoundaboutHD checkpoint pair also differs in its Faster_Block/CGLU configuration, so that pair does not isolate channel removal alone.

## Latest manuscript comparison

The current manuscript compares three UA-DETRAC detector configurations. The table and linked CSV reproduce its rounded values.

| Detector | Parameters, M | Operations, G | Weights, MiB | AP50, % | AP, % | Detector time, ms | Detector rate, FPS |
|:--|--:|--:|--:|--:|--:|--:|--:|
| RT-DETR-R18 | 19.9 | 57.0 | 38.6 | 97.04 | 85.33 | 27.41 | 36.5 |
| CDFF-DETR | 12.3 | 55.1 | 23.9 | 97.89 | 85.45 | 30.91 | 32.3 |
| **CDFF-DETR (pruned)** | **8.9** | **39.7** | **17.4** | 97.57 | **85.72** | 27.45 | 36.4 |

Relative to unpruned CDFF-DETR, the manuscript reports 27.6% fewer parameters, 27.9% fewer operations and a 27.2% smaller checkpoint. AP50 decreases by 0.32 percentage points and AP increases by 0.27 points. Detector time falls by 11.2%, corresponding to a 12.6% higher detector rate. These reported changes are retained in the [compression CSV](../results/detector_compression.csv); they should not be treated as newly measured full-precision profile values.

Pruned CDFF-DETR reaches almost the same detector time as RT-DETR-R18, with higher AP and fewer parameters in this comparison. With its pruned detections, NAHCTrack improves HOTA over ByteTrack by 2.85 points on UA-DETRAC and 2.78 points on RoundaboutHD. See the [tracking comparison](results.md) and [component ablation](ablation.md).

## Accuracy, resource and timing protocol

AP50 uses confidence-ranked, one-to-one detection matching at IoU 0.5. AP averages thresholds 0.50, 0.55, …, 0.95, with class averaging. Detection validation and car-only tracking have different sample and class scopes. Checkpoint size is file size in MiB, not runtime memory consumption.

The current UA-DETRAC timing uses the unified detector-stage benchmark on the AMD Ryzen 7 6800H/Radeon RX 6800S workstation, with 24 GB RAM, Windows 11, ONNX Runtime DirectML, FP32 and batch size one. Every detector receives a 640 × 640 input. Each configuration has **240 timed observations**: four 20-frame clips, repeated three times, with one detector session active. Time includes preprocessing, network execution and detection postprocessing; it excludes video decoding, tracking, rendering and disk writes. The unrounded CDFF-DETR means are 30.913251 and 27.452192 ms.

Detector rate is 1000 / mean detector time in ms, calculated before rounding. The complete detection-plus-tracking measurements use their own timing batches and boundaries; the detector values above should not be substituted into those totals.

The [archived v31 comparison](../results/archive/v31_detector_comparison.csv) preserves the earlier five-detector tables and their benchmark protocol. Its fused-model UA-DETRAC operation count is 58.336 G, whereas the latest manuscript reports 55.1 G. A common-protocol profile reconciling those counts is not available, so the two tables remain separate. The archived 31.9% operation reduction and historical detector timings are not mixed with the current manuscript table.
