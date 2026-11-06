# Experimental results

[README](../README.md) · [Evaluation protocol](evaluation.md) · [CSV data](../results/README.md)

## Main comparison

The [104-row CSV](../results/tracker_comparison.csv) reports 26 tracker configurations under two datasets and two detectors, including COTracker and CHTracker with and without ReID. The table below compares the included ByteTrack baseline with NAHCTrack; values are ByteTrack → NAHCTrack.

| Dataset | Detector | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ |
|:--|:--|--:|--:|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 74.59 → **80.96** | 74.85 → **80.98** | 83.78 → **90.70** | 90.77 → **94.08** | 5 → **2** |
| UA-DETRAC | Pruned | 77.01 → **82.83** | 77.86 → **83.38** | 85.97 → **91.45** | 93.10 → **95.78** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 67.60 → **76.60** | 65.79 → **75.82** | 72.38 → **79.91** | 77.01 → **82.89** | 102 → **67** |
| RoundaboutHD | Pruned | 67.66 → **76.46** | 66.11 → **75.69** | 72.19 → **79.83** | 76.85 → **82.41** | 95 → **69** |

<img src="../assets/comparison.png" alt="Twenty-six tracker configurations across four IDSW–HOTA–IDF1 panels" width="100%">

The axes show IDSW, HOTA and IDF1; projections retain the actual metric positions. Hollow/filled markers distinguish configurations without/with ReID. The red star denotes NAHCTrack. Shading marks the region with no fewer switches and no higher HOTA or IDF1 than NAHCTrack.

Across the four settings, NAHCTrack reduces IDSW from 204 to 138 (32.4%) and improves HOTA by 5.82–9.00 percentage points. It leads HOTA, AssA and IDF1 on pruned UA-DETRAC and both RoundaboutHD settings. On RoundaboutHD, MotionTrack has fewer switches (55/56 versus 67/69); SparseTrack, TrackSSM and both CHTracker configurations have higher MOTA.

NAHCTrack's tracking times are 13.14/13.22 ms on UA-DETRAC and 36.26/36.13 ms on RoundaboutHD (original/pruned). These exclude detection, decoding and display. Both original- and pruned-detector experiments remain part of the reported comparison. The original RoundaboutHD model is available through the [detector guide](detectors.md), with a [reproduction package](roundabout_reproduction.md) for the ByteTrack and NAHCTrack rows. UA-DETRAC and pruned weights are not distributed.

## Component ablation

The [32-row factorial experiment](../results/ablation.csv) evaluates all eight A/B/C combinations under the four settings, using identical detections, thresholds and lifecycle rules.

| Component | Change |
|:--|:--|
| A | CIAN process- and observation-noise adaptation |
| B | Complete high-confidence policy: dominance reassignment, fixed-area recovery and forecast-calibrated HC-IoU recovery |
| C | Low-confidence screening with calibrated interval support |

A alone improves HOTA by 5.07/4.83 points on UA-DETRAC and 5.20/5.28 points on RoundaboutHD. On RoundaboutHD, adding B to A reduces IDSW from 93/85 to 70/65 and raises IDF1 from 78.26/78.20 to 82.11/81.76. Adding C to AB further improves HOTA by 1.30/0.51 and 1.63/1.55 points on the two datasets.

ABC gives the highest HOTA, AssA and IDF1 among the combinations, allowing rounded ties on original-detector UA-DETRAC. It does not minimize every switch count: on pruned RoundaboutHD, AB has 65 switches and ABC has 69, while HOTA rises from 74.91 to 76.46.

## Parameter sensitivity

The [98-row sensitivity export](../results/sensitivity.csv) contains 49 plotted values per dataset with pruned CDFF-DETR. Each sweep changes one parameter around a common center.

| Parameter | Center | Evaluated values |
|:--|--:|:--|
| `track_thresh` | 0.65 | 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75 |
| `gamma` | 64 | 8, 16, 24, 32, 48, 64, 96 |
| `r_min` | 0.001 | 1/3000, 0.001, 0.003, 0.01, 0.03, 0.1 |
| `q_min` | 0.125 | 0.0625, 0.125, 0.25, 0.5, 1, 1.5, 2 |
| `match_thresh` | 0.8 | 0.6, 0.7, 0.75, 0.8, 0.85, 0.9 |
| `hist_cap` | 16 | 8, 16, 24, 32, 48 |
| `s_compete` | 0.3 | 0.2, 0.3, 0.4, 0.5, 0.6, 0.7 |
| `n_selfcheck` | 4 | 1, 2, 3, 4, 5 |

The center gives HOTA 82.8299 on UA-DETRAC and 76.4607 on RoundaboutHD. It is best or tied best in six of the eight equal-dataset mean-HOTA sweeps. Smaller `q_min` and three self-check samples improve the mean by less than 0.002 points. The study supports local stability; it does not establish that every selected value is individually optimal. These are accuracy sweeps, not latency measurements.
