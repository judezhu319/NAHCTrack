# Component ablation

[README](../README.md) · [Method](method.md) · [Evaluation protocol](evaluation.md) · [CSV](../results/ablation.csv)

The current full-factorial experiment evaluates all eight combinations of three components under four dataset–detector settings. Detections, frame ranges, the 0.65 high-confidence split, lifecycle rules and evaluation settings remain fixed. A/B/C are disabled in the neutral ByteTrack baseline; ABC is the full NAHCTrack.

| Component | Change |
|:--|:--|
| A | CIAN process- and observation-noise adaptation, without small-target damping |
| B | Complete high-score policy: dominance reassignment, fixed-area lost-track recovery and forecast-calibrated HC-IoU recovery |
| C | Low-score screening with calibrated interval support |

B denotes the whole high-score policy, not only a similarity formula. The [32-row export](../results/ablation.csv) includes HOTA, DetA, AssA, MOTA, IDF1, counts and measured tracker time. Ratio metrics are four-view equal-weight means; counts are sums. RoundaboutHD uses the current valid-GT-priority parking-ignore protocol.

## UA-DETRAC

| Variant | CDFF HOTA | CDFF AssA | CDFF IDF1 | CDFF IDSW | Pruned HOTA | Pruned AssA | Pruned IDF1 | Pruned IDSW |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| baseline | 74.59 | 74.85 | 90.77 | 5 | 77.01 | 77.86 | 93.10 | 2 |
| A | 79.66 | 79.56 | 93.00 | 3 | 81.84 | 81.93 | 94.50 | 1 |
| B | 74.52 | 74.81 | 90.71 | 3 | 76.86 | 77.76 | 92.97 | 0 |
| C | 75.49 | 75.76 | 91.40 | 5 | 77.39 | 78.24 | 93.37 | 2 |
| AB | 79.66 | 79.56 | 93.01 | 3 | 82.32 | 82.88 | 95.44 | 0 |
| AC | 80.96 | 80.98 | 94.07 | 2 | 82.35 | 82.43 | 94.84 | 1 |
| BC | 75.42 | 75.71 | 91.35 | 3 | 77.23 | 78.14 | 93.24 | 0 |
| ABC | 80.96 | 80.98 | 94.08 | 2 | 82.83 | 83.38 | 95.78 | 0 |

## RoundaboutHD

| Variant | CDFF HOTA | CDFF AssA | CDFF IDF1 | CDFF IDSW | Pruned HOTA | Pruned AssA | Pruned IDF1 | Pruned IDSW |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| baseline | 67.60 | 65.79 | 77.01 | 102 | 67.66 | 66.11 | 76.85 | 95 |
| A | 72.80 | 70.42 | 78.26 | 93 | 72.94 | 70.88 | 78.20 | 85 |
| B | 68.99 | 68.66 | 79.97 | 72 | 68.95 | 68.77 | 79.73 | 65 |
| C | 68.93 | 66.67 | 77.66 | 98 | 68.86 | 66.72 | 77.18 | 101 |
| AB | 74.97 | 74.54 | 82.11 | 70 | 74.91 | 74.61 | 81.76 | 65 |
| AC | 74.33 | 71.49 | 78.91 | 91 | 74.35 | 71.67 | 78.57 | 91 |
| BC | 70.45 | 69.82 | 80.90 | 66 | 70.18 | 69.48 | 80.22 | 70 |
| ABC | 76.60 | 75.82 | 82.89 | 67 | 76.46 | 75.69 | 82.41 | 69 |

## What the combinations establish

CIAN supplies most of the HOTA gain from the neutral baseline: A alone improves HOTA by 5.07/4.83 points on UA-DETRAC and 5.20/5.28 points on RoundaboutHD (original/pruned detectors). It improves AssA and IDF1 in all four settings.

The high-score policy contributes to identity recovery. On RoundaboutHD, adding B to A reduces IDSW from 93/85 to 70/65 and raises IDF1 from 78.26/78.20 to 82.11/81.76. B alone also reduces switches, but has much lower HOTA than the complete method. These outcomes distinguish identity recovery from overall detection–association quality.

Adding low-score screening to AB improves HOTA by 1.30/0.51 points on UA-DETRAC and 1.63/1.55 points on RoundaboutHD. The complete method has the highest HOTA, AssA and IDF1 among the displayed combinations, with rounded ties on original-detector UA-DETRAC. It does not minimize every switch count: on pruned RoundaboutHD, AB has 65 switches and ABC has 69, while ABC improves HOTA from 74.91 to 76.46 and IDF1 from 81.76 to 82.41.

## Measured tracking cost

ABC takes 13.14/13.22 ms per frame on UA-DETRAC and 36.26/36.13 ms on RoundaboutHD. These are tracker-only intervals including result-row construction. The A/AB/AC/ABC values come from the completed no-damping measurements; baseline/B/C/BC keep the existing factorial timing batch. ABC reuses the same observations as the main NAHCTrack timing. The repeated measurements are not evidence that every timing difference between batches is caused by the removed damping rule.

The prior experiment used a different working point and evaluation range. Its tables, including the five-way noise replacement comparison, are retained in the [archive](../results/archive/README.md); their scores must not be presented as current-parameter results.

## Run a component configuration

```python
from nahctrack import NAHCTrack, TrackerConfig

tracker = NAHCTrack(config=TrackerConfig.from_ablation("AB"), frame_rate=30)
```

Use `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` or `ABC`, and the same detections for each variant. See the [API](api.md) and [reproducibility note](reproducibility.md) for input and evaluation requirements.
