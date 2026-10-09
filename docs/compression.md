# Detector compression

[README](../README.md) · [Evaluation](evaluation.md) · [Deployment](deployment.md) · [CSV](../results/detector_compression.csv)

The v29 experiments use original and compressed CDFF-DETR checkpoints as fixed inputs to tracking. Compression reduces detector cost; CIAN and HC-IoU operate on the resulting boxes. Detector weights and the training/compression pipeline are outside this tracker release.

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

| Quantity | UA original | UA compressed | Change | Round original | Round compressed | Change |
|:--|--:|--:|--:|--:|--:|--:|
| Parameters, millions | 12.24 | 8.82 | −27.9% | 10.85 | 8.94 | −17.7% |
| Operations, billions | 58.34 | 39.71 | −31.9% | 55.03 | 40.78 | −25.9% |
| Checkpoint size, MiB | 23.88 | 17.35 | −27.3% | 21.17 | 17.49 | −17.4% |
| AP50, % | 97.89 | 97.57 | −0.32 pp | 92.69 | 91.98 | −0.71 pp |
| AP, % | 85.45 | 85.72 | +0.27 pp | 83.89 | 83.38 | −0.51 pp |
| Detector time, ms | 31.44 | 28.42 | −9.6% | 42.55 | 39.60 | −6.9% |
| Detector rate, FPS | 31.8 | 35.2 | +10.6% | 23.5 | 25.3 | +7.5% |

Changes are the manuscript's reported values; recomputing a percentage from rounded table entries may give a slightly different last digit. The [CSV](../results/detector_compression.csv) preserves these changes and labels relative percentages separately from percentage-point differences.

Parameters refer to fused models. Operations are twice the THOP multiply–accumulate count at `640 × 640` input for the operators supported by that profiler. Checkpoint size is file size, not runtime memory consumption.

AP50 integrates the precision–recall curve after confidence-ranked, one-to-one detection matching at IoU `0.5`. AP averages localization thresholds `0.50, 0.55, …, 0.95`, with class averaging. UA-DETRAC values are the checkpoints' saved four-class validation results. RoundaboutHD uses a separate 3,600-image car/truck validation. These detection scores have a different class and sample scope from car-only tracking.

Detector time includes preprocessing, network inference and postprocessing from the paired ByteTrack timing runs. It excludes tracking, decoding and display. The [workstation protocol](evaluation.md#workstation-timing) gives hardware, native image sizes, warm-up and timed frames. Detector FPS is the reciprocal of mean detector time; it is not the complete CHART pipeline rate.

Compression reduces measured detector latency by 9.6% and 6.9%, with AP changes of +0.27 and −0.51 points. The operation reductions of 31.9% and 25.9% are larger than the latency reductions; the measured boundary also includes preprocessing and postprocessing. With these compressed detections, CHART still improves HOTA over ByteTrack by 2.85 points on UA-DETRAC and 2.78 points on RoundaboutHD. See the [paired tracking results](evaluation.md#main-comparison) and the [component ablation](ablation.md).
