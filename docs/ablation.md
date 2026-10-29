# Component ablation

[README](../README.md) · [Method](method.md) · [Evaluation protocol](evaluation.md) · [CSV](../results/ablation.csv)

The factorial experiment in the latest NAHCTrack manuscript evaluates all eight combinations of the three components under four dataset–detector settings. Every setting keeps detections, frame ranges, lifecycle rules and evaluation settings fixed. The baseline is the included ByteTrack variant; `ABC` is NAHCTrack.

| Component | Change |
|:--|:--|
| A | CIAN process- and observation-noise adaptation |
| B | Complete high-score stage: dominance reassignment, fixed-area lost-track recovery and forecast-calibrated HC-IoU recovery |
| C | Low-score screening with calibrated interval support |

B denotes the whole high-score policy, not only its similarity formula. HOTA and IDF1 are percentages, averaged equally across the four views; IDSW is their summed count. HOTA first averages its localization thresholds within each view. The [CSV](../results/ablation.csv) contains all 32 setting–variant rows.

## UA-DETRAC

| Variant | CDFF HOTA | CDFF IDF1 | CDFF IDSW | Pruned HOTA | Pruned IDF1 | Pruned IDSW |
|:--|--:|--:|--:|--:|--:|--:|
| baseline | 73.74 | 89.62 | 7 | 75.85 | 91.10 | 2 |
| A | 75.93 | 91.64 | 6 | 77.93 | 93.02 | 1 |
| B | 73.50 | 89.40 | 4 | 76.02 | 91.79 | 0 |
| C | 74.44 | 90.13 | 7 | 76.13 | 91.31 | 2 |
| AB | 75.92 | 91.64 | 3 | 78.40 | 93.98 | 0 |
| AC | 76.64 | 92.15 | 6 | 78.22 | 93.23 | 1 |
| BC | 74.19 | 89.91 | 4 | 76.31 | 91.99 | 0 |
| ABC (NAHCTrack) | 76.64 | 92.15 | 3 | 78.70 | 94.19 | 0 |

## RoundaboutHD

| Variant | CDFF HOTA | CDFF IDF1 | CDFF IDSW | Pruned HOTA | Pruned IDF1 | Pruned IDSW |
|:--|--:|--:|--:|--:|--:|--:|
| baseline | 45.06 | 45.69 | 109 | 44.76 | 45.01 | 110 |
| A | 46.00 | 46.21 | 105 | 45.60 | 45.36 | 105 |
| B | 45.74 | 47.16 | 71 | 45.56 | 46.65 | 74 |
| C | 45.78 | 46.35 | 111 | 45.45 | 45.75 | 114 |
| AB | 46.96 | 47.81 | 74 | 46.82 | 47.38 | 71 |
| AC | 46.72 | 46.87 | 103 | 46.32 | 46.10 | 105 |
| BC | 46.50 | 47.85 | 73 | 46.25 | 47.40 | 78 |
| ABC (NAHCTrack) | 47.72 | 48.50 | 73 | 47.54 | 48.14 | 71 |

## What the combinations establish

**CIAN improves the starting state estimate.** A alone raises HOTA by 2.19 and 2.08 points on UA-DETRAC, and by 0.94 and 0.84 points on RoundaboutHD, for the original and pruned detectors respectively. IDF1 improves in all four settings. These comparisons isolate adaptive filtering from historical association.

**The high-score stage contributes most directly to identity recovery.** Adding B to A reduces IDSW from 6 to 3 and from 1 to 0 on UA-DETRAC, and from 105 to 74 and from 105 to 71 on RoundaboutHD. RoundaboutHD IDF1 also rises by 1.60 and 2.02 points. This does not imply a gain in every metric: on original-detector UA-DETRAC, A to AB changes HOTA from 75.93 to 75.92, while B alone reduces HOTA from 73.74 to 73.50 even as switches fall from 7 to 4.

**The low-score stage complements the high-score policy.** Adding C to AB improves HOTA by 0.72 and 0.30 points on UA-DETRAC and by 0.76 and 0.72 points on RoundaboutHD; IDF1 also improves in every setting. C alone is not an identity-recovery mechanism: it leaves UA-DETRAC IDSW unchanged and increases RoundaboutHD switches from 109 to 111 and from 110 to 114. With A and B active, adding C changes the RoundaboutHD counts from 74 to 73 and leaves 71 unchanged.

**The complete method balances continuity and overall tracking quality.** ABC achieves the highest HOTA and IDF1 among these combinations in all four settings, tying AC on original-detector UA-DETRAC. It does not minimize every switch count: on original-detector RoundaboutHD, B alone has 71 switches versus ABC's 73. ABC gains 1.98 HOTA points (45.74 → 47.72) and 1.34 IDF1 points (47.16 → 48.50) over B alone. The complete method is selected for that joint result, not because every component monotonically improves every metric.


## Tracking cost and additional controls

The [CSV](../results/ablation.csv) now includes the manuscript's fixed-cache tracker times. The complete method takes 9.27/8.95 ms per frame on UA-DETRAC and 35.03/33.99 ms on RoundaboutHD (original/pruned detector). Relative to ByteTrack, the reported increments are 8.30/8.04 and 31.81/30.91 ms. These tracker-only measurements exclude detector execution and differ from the directly measured stages in the full online pipeline.

The newer [fixed-association noise controls](supplementary.md#e3-noise-replacement-with-fixed-association) compare KF, NSA-KF, DANKF-style, CIAN-cost and CIAN. They answer a different question from enabling A/B/C: whether the particular noise signal improves the otherwise fixed HC-IoU tracker. All five results are retained, including higher HOTA for NSA-KF and DANKF-style. The [parameter sweeps](supplementary.md#e2-parameter-sensitivity) retain the original defaults and report sensitivity without retuning the main result.

## Run a component configuration

```python
from nahctrack import NAHCTrack, TrackerConfig

tracker = NAHCTrack(config=TrackerConfig.from_ablation("AB"), frame_rate=30)
```

Use one of `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` or `ABC`, and use the same detections for every variant. See the [API](api.md) for the input contract and [reproducibility note](reproducibility.md) for the required evaluation inputs. Configuration definitions are in [`src/chart/config.py`](../src/chart/config.py); the stage policies are in [`stagewise_tracker.py`](../src/chart/_vendor/stagewise_tracker.py) and [`unified_iou.py`](../src/chart/_vendor/unified_iou.py).
