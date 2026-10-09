# Tracker comparison

[README](../README.md) · [Evaluation protocol](evaluation.md) · [Module ablation](ablation.md)

These are the 14 tracker configurations in manuscript revision 31, unchanged from revision 29. Each configuration is evaluated with both detectors on both datasets. The [CSV](../results/tracker_comparison.csv) contains all 56 rows, including appearance use and timing scope. Rates are percentages macro-averaged over four sequences/views; IDSW is a sum. Higher HOTA, AssA, MOTA and IDF1 and lower IDSW and time are preferred.

<img src="../assets/comparison.png" alt="Identity switches, IDF1 and processing time across four dataset–detector settings" width="100%">

The red volume contains configurations with no better IDF1, no fewer switches and no shorter processing time than CHART, with at least one strict improvement for CHART. It is a joint comparison region, not a claim that CHART is best on each axis. StrongSORT++ (†) includes full-sequence AFLink/GSI; its amortized time is not causal online latency. See the [hardware and measurement scopes](evaluation.md) before comparing timing.

CHART has the fewest ID switches in all four settings, including one tie, while the leading HOTA and IDF1 values depend on the dataset and tracker. Relative to ByteTrack, CHART raises HOTA by 2.66–2.90 percentage points and IDF1 by 2.53–3.13 points. Its additional association work increases measured processing time; the paper reports that cost alongside identity continuity.

## UA-DETRAC · CDFF-DETR

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Time (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 77.20 | 75.82 | 91.78 | 91.29 | 28 | 40.10 |
| ByteTrack | — | 73.74 | 74.11 | 81.19 | 89.62 | 7 | 33.25 |
| OC-SORT | — | 82.06 | 81.96 | 92.17 | 94.65 | 6 | 43.29 |
| SFSORT | — | 79.58 | 79.03 | 89.42 | 92.38 | 16 | 36.91 |
| Hybrid-SORT | — | 78.77 | 79.63 | 86.44 | 92.99 | 11 | 46.31 |
| BoostTrack | — | 74.16 | 75.24 | 80.64 | 88.67 | 29 | 45.65 |
| Deep SORT | Yes | 74.64 | 73.58 | 86.15 | 89.22 | 34 | 176.22 |
| BoT-SORT | Yes | 78.99 | 78.94 | 88.69 | 93.05 | 3 | 185.78 |
| StrongSORT | Yes | 73.67 | 74.72 | 77.86 | 86.64 | 36 | 190.61 |
| StrongSORT++ | Yes | 73.42 | 74.63 | 77.10 | 86.51 | 23 | 174.89† |
| Deep OC-SORT | Yes | 81.30 | 80.84 | 91.68 | 93.85 | 17 | 175.80 |
| Hybrid-SORT | Yes | 77.97 | 77.30 | 87.47 | 90.91 | 24 | 179.12 |
| BoostTrack | Yes | 73.57 | 74.05 | 80.51 | 87.50 | 59 | 178.08 |
| **CHART** | — | 76.64 | 76.77 | 86.53 | 92.15 | 3 | 51.35 |

## UA-DETRAC · CDFF-DETR (pruned)

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Time (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 77.70 | 76.34 | 91.52 | 91.28 | 24 | 37.45 |
| ByteTrack | — | 75.85 | 76.35 | 83.72 | 91.10 | 2 | 30.12 |
| OC-SORT | — | 82.54 | 82.34 | 92.04 | 94.60 | 3 | 39.10 |
| SFSORT | — | 80.91 | 79.63 | 91.33 | 92.18 | 20 | 33.88 |
| Hybrid-SORT | — | 80.86 | 80.83 | 89.49 | 93.52 | 3 | 42.34 |
| BoostTrack | — | 78.37 | 78.30 | 87.95 | 92.51 | 13 | 41.51 |
| Deep SORT | Yes | 75.31 | 74.13 | 86.82 | 89.17 | 27 | 161.99 |
| BoT-SORT | Yes | 81.14 | 81.20 | 90.42 | 94.39 | 1 | 172.89 |
| StrongSORT | Yes | 78.07 | 77.05 | 87.03 | 89.74 | 35 | 175.75 |
| StrongSORT++ | Yes | 78.89 | 78.76 | 86.78 | 90.90 | 13 | 159.50† |
| Deep OC-SORT | Yes | 82.30 | 82.09 | 91.72 | 94.58 | 8 | 162.77 |
| Hybrid-SORT | Yes | 80.11 | 79.00 | 89.92 | 92.03 | 15 | 165.76 |
| BoostTrack | Yes | 77.83 | 77.36 | 87.69 | 91.71 | 31 | 163.20 |
| **CHART** | — | 78.70 | 79.36 | 88.13 | 94.19 | 0 | 47.33 |

## RoundaboutHD · CDFF-DETR

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Time (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 44.19 | 57.03 | -64.13 | 40.46 | 216 | 41.28 |
| ByteTrack | — | 45.06 | 65.12 | -95.15 | 45.69 | 109 | 50.25 |
| OC-SORT | — | 50.66 | 70.68 | -62.88 | 47.59 | 123 | 42.88 |
| SFSORT | — | 48.94 | 65.39 | -61.25 | 45.70 | 158 | 33.84 |
| Hybrid-SORT | — | 43.59 | 66.19 | -137.11 | 40.32 | 132 | 50.16 |
| BoostTrack | — | 40.48 | 63.36 | -175.68 | 35.21 | 222 | 46.15 |
| Deep SORT | Yes | 46.17 | 63.11 | -68.66 | 44.21 | 185 | 314.79 |
| BoT-SORT | Yes | 51.68 | 72.95 | -66.49 | 50.04 | 78 | 369.42 |
| StrongSORT | Yes | 39.96 | 63.49 | -187.82 | 34.41 | 251 | 372.47 |
| StrongSORT++ | Yes | 39.23 | 63.21 | -202.45 | 34.17 | 218 | 467.50† |
| Deep OC-SORT | Yes | 47.11 | 67.46 | -93.23 | 43.14 | 143 | 303.81 |
| Hybrid-SORT | Yes | 45.44 | 70.29 | -129.69 | 43.32 | 168 | 295.82 |
| BoostTrack | Yes | 39.59 | 60.76 | -177.04 | 34.27 | 267 | 303.38 |
| **CHART** | — | 47.72 | 70.32 | -88.13 | 48.50 | 73 | 122.01 |

## RoundaboutHD · CDFF-DETR (pruned)

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Time (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 43.92 | 56.32 | -62.42 | 39.98 | 215 | 38.60 |
| ByteTrack | — | 44.76 | 65.21 | -103.18 | 45.01 | 110 | 47.50 |
| OC-SORT | — | 50.63 | 70.33 | -61.21 | 47.37 | 111 | 40.03 |
| SFSORT | — | 48.54 | 65.58 | -67.42 | 44.92 | 149 | 30.74 |
| Hybrid-SORT | — | 43.19 | 65.85 | -143.79 | 39.44 | 145 | 46.00 |
| BoostTrack | — | 41.10 | 64.07 | -172.69 | 35.86 | 188 | 43.49 |
| Deep SORT | Yes | 45.96 | 62.51 | -67.56 | 43.72 | 183 | 295.07 |
| BoT-SORT | Yes | 50.80 | 72.32 | -75.70 | 48.61 | 78 | 347.66 |
| StrongSORT | Yes | 40.55 | 63.78 | -182.31 | 34.85 | 225 | 360.52 |
| StrongSORT++ | Yes | 39.77 | 62.94 | -191.49 | 34.66 | 194 | 393.53† |
| Deep OC-SORT | Yes | 47.94 | 68.92 | -88.15 | 44.21 | 147 | 281.37 |
| Hybrid-SORT | Yes | 45.18 | 70.90 | -136.52 | 42.02 | 169 | 288.51 |
| BoostTrack | Yes | 41.06 | 63.95 | -173.65 | 35.90 | 222 | 279.55 |
| **CHART** | — | 47.54 | 70.68 | -93.52 | 48.14 | 71 | 117.82 |

RoundaboutHD counts unannotated parked vehicles outside the marked conflict regions as false positives. This protocol can produce negative MOTA, even when identities are maintained for visible annotated vehicles. The dataset views were also used during method development; these results are internal validation.
