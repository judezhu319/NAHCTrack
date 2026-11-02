# Detector compression

[README](../README.md) · [Evaluation](evaluation.md) · [Deployment](deployment.md) · [Detector comparison CSV](../results/detector_comparison.csv) · [Compression CSV](../results/detector_compression.csv)

NAHCTrack uses original and pruned CDFF-DETR detections to test whether noise adaptation and history-calibrated association remain effective after detector compression. The latest paired detector measurements reduce detection time from **25.67 to 21.81 ms** on UA-DETRAC and from **27.26 to 23.65 ms** on RoundaboutHD. Detector weights and the training/pruning pipeline are outside this tracker release.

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

The 149-layer profile describes the UA-DETRAC pair. The current RoundaboutHD comparison uses a 12.3 M-parameter original detector. Its original and pruned models both use Faster_Block without CGLU and share the same backbone/head configuration and module types. Their saved records do not establish that this original checkpoint is the direct parent of the pruned checkpoint.

## Detection accuracy and time

These results use the October 31 full-validation AP recomputation and the three-detector timing batches. AP50 and AP are percentages. The [CSV](../results/detector_comparison.csv) retains unrounded measurements and their source labels.

| Dataset | Detector | AP50 | AP | Detector time, ms | Detector rate, FPS |
|:--|:--|--:|--:|--:|--:|
| UA-DETRAC | RT-DETR-R18 | 98.04 | 85.76 | 21.56 | 46.39 |
| UA-DETRAC | CDFF-DETR | 97.90 | 85.40 | 25.67 | 38.96 |
| UA-DETRAC | CDFF-DETR (pruned) | 97.58 | 85.72 | 21.81 | 45.86 |
| RoundaboutHD | RT-DETR-R18 | 91.54 | 81.66 | 21.37 | 46.79 |
| RoundaboutHD | CDFF-DETR | 92.98 | 84.92 | 27.26 | 36.68 |
| RoundaboutHD | CDFF-DETR (pruned) | 91.98 | 83.38 | 23.65 | 42.28 |

Pruning reduces mean detector time by **15.1% / 13.3%** on UA-DETRAC / RoundaboutHD, with detector rate increasing by **17.7% / 15.3%**. AP changes by **+0.31 / −1.54 percentage points**, calculated before rounding. On UA-DETRAC, RT-DETR-R18 and pruned CDFF-DETR have close mean times and their ordering differs across repeats. On RoundaboutHD, all three repeats order the detectors from fastest to slowest as RT-DETR-R18, pruned CDFF-DETR and original CDFF-DETR.

With pruned detections, the current NAHCTrack configuration improves HOTA over its matched ByteTrack baseline by 5.82 points on UA-DETRAC and 8.80 points on RoundaboutHD. See the [tracking comparison](results.md) and [component ablation](ablation.md).

## Checkpoint and operation profiles

Parameters below count the saved, unfused checkpoint. Operations are the fused-model THOP estimate at 640 × 640, counting a multiply-add as two operations. The estimate covers supported modules; it is not an exhaustive count of functional and attention operations. File size is the saved checkpoint size in MiB.

| Dataset | Detector | Parameters, M | Operations, G | Checkpoint, MiB |
|:--|:--|--:|--:|--:|
| UA-DETRAC | RT-DETR-R18 | 20.09 | 56.95 | 38.63 |
| UA-DETRAC | CDFF-DETR | 12.31 | 58.34 | 23.88 |
| UA-DETRAC | CDFF-DETR (pruned) | 8.87 | 39.71 | 17.35 |
| RoundaboutHD | RT-DETR-R18 | 20.09 | 56.95 | 38.59 |
| RoundaboutHD | CDFF-DETR | 12.31 | 58.34 | 23.83 |
| RoundaboutHD | CDFF-DETR (pruned) | 9.00 | 40.78 | 17.49 |

The source profiles give parameter reductions of **27.9% / 26.9%**, operation reductions of **31.9% / 30.1%** and checkpoint-size reductions of **27.3% / 26.6%** on UA-DETRAC / RoundaboutHD. The two pruned detectors have different channel widths, so their resource counts are reported separately.

The [Sensors manuscript transcription](../results/archive/sensors_20261101_detector_comparison.csv) preserves its common resource columns and UA-DETRAC RT-DETR-R18 AP50/AP of 97.04/85.26. The corresponding source recomputation gives 98.04/85.76, and the source profiles differ from the manuscript's 55.1 G original-detector count. The tables above use the recorded measurements. The [October 29 table](../results/archive/manuscript_20261029_detector_comparison.csv) and [v31 table](../results/archive/v31_detector_comparison.csv) remain available as earlier versions.

## Accuracy and timing protocol

Detection accuracy uses **1,044 UA-DETRAC images** with four-class macro averaging (car, bus, van, others), and **3,600 RoundaboutHD images** with two-class macro averaging (car, truck). All 300 detector queries are retained for confidence-ranked, one-to-one AP matching, without a tracking confidence cutoff or NMS. AP50 uses IoU 0.5; AP averages IoU thresholds 0.50, 0.55, …, 0.95. The RoundaboutHD parking-region rule applies to tracking evaluation, not detector AP. Jetson backend accuracy uses a separate [held-out subset](deployment.md#platform-and-detector-benchmark).

Detector timing uses the AMD Ryzen 7 6800H / Radeon RX 6800S workstation with 24 GB RAM, Windows 11, ONNX Runtime DirectML, FP32, one thread and batch size one. Each dataset supplies the same 80 images to all three detectors, repeated three times with model and sequence order rotated. Each configuration therefore has **240 timed observations**. Time includes preprocessing, network execution and detection postprocessing; it excludes video decoding, tracking, rendering and disk writes.

Detector rate is 1000 divided by the unrounded mean detector time in ms. This experiment measures detector time independently. Its values should not be added to tracking times from another batch and presented as measured end-to-end performance.
