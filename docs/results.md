# Tracker comparison

[README](../README.md) · [Evaluation protocol](evaluation.md) · [Module ablation](ablation.md) · [Supplementary experiments](supplementary.md)

The October 2026 NAHCTrack manuscript compares **16 tracker configurations** with two detectors on two datasets. The [64-row CSV](../results/tracker_comparison.csv) contains all accuracy values and direct detection, tracking and total-time measurements, including repeat standard deviations. FastTracker and TrackTrack are included. Rates are percentages macro-averaged across four sequences/views; IDSW is summed.

<img src="../assets/comparison.png" alt="Accuracy, identity continuity and measured processing cost across four dataset–detector settings" width="100%">

NAHCTrack has the fewest identity switches in each setting, with one tie. Relative to ByteTrack, HOTA improves by 2.66–2.90 percentage points and IDF1 by 2.53–3.13 points. Across the four settings, switches fall from 228 to 147 (35.5%). Other methods lead in HOTA, MOTA or IDF1; the demonstrated advantage is identity continuity without an appearance encoder.

Det/Trk below gives the directly measured detection/tracking stages in ms/frame. Total is the independently timed mean processing cost, including the small interval between stage timers. **± is the sample standard deviation of three repeat means.** StrongSORT++ (†) includes full-sequence AFLink/GSI post-processing and has one run, so no between-repeat standard deviation is reported. Its value is an amortized processing cost, not online latency. The batches differ in thread settings and runtime state; time ordering describes these measured implementations. Full timing columns are in [timing_stages.csv](../results/timing_stages.csv).

## UA-DETRAC · CDFF-DETR

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Det/Trk (ms) | Total (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 77.20 | 75.82 | 91.78 | 91.29 | 28 | 37.41/2.30 | 40.10 ± 0.14 |
| ByteTrack | — | 73.74 | 74.11 | 81.19 | 89.62 | 7 | 31.44/1.39 | 33.25 ± 0.77 |
| OC-SORT | — | 82.06 | 81.96 | 92.17 | 94.65 | 6 | 39.57/3.32 | 43.29 ± 0.16 |
| SFSORT | — | 79.58 | 79.03 | 89.42 | 92.38 | 16 | 35.82/0.71 | 36.91 ± 0.37 |
| Hybrid-SORT | — | 78.77 | 79.63 | 86.44 | 92.99 | 11 | 40.18/5.66 | 46.31 ± 1.72 |
| BoostTrack | — | 74.16 | 75.24 | 80.64 | 88.67 | 29 | 40.64/4.47 | 45.65 ± 1.62 |
| FastTracker | — | 74.95 | 75.07 | 85.16 | 91.05 | 5 | 34.71/1.22 | 35.93 ± 0.78 |
| Deep SORT | Yes | 74.64 | 73.58 | 86.15 | 89.22 | 34 | 40.27/135.50 | 176.22 ± 2.35 |
| BoT-SORT | Yes | 78.99 | 78.94 | 88.69 | 93.05 | 3 | 40.27/145.02 | 185.78 ± 1.39 |
| StrongSORT | Yes | 73.67 | 74.72 | 77.86 | 86.64 | 36 | 39.58/150.60 | 190.61 ± 0.43 |
| StrongSORT++ | Yes | 73.42 | 74.63 | 77.10 | 86.51 | 23 | 39.76/134.74 | 174.89 † |
| Deep OC-SORT | Yes | 81.30 | 80.84 | 91.68 | 93.85 | 17 | 40.91/134.44 | 175.80 ± 2.78 |
| Hybrid-SORT | Yes | 77.97 | 77.30 | 87.47 | 90.91 | 24 | 40.87/137.71 | 179.12 ± 2.10 |
| BoostTrack | Yes | 73.57 | 74.05 | 80.51 | 87.50 | 59 | 41.36/136.21 | 178.08 ± 2.58 |
| TrackTrack | Yes | 77.29 | 77.40 | 85.48 | 91.46 | 4 | 36.29/87.18 | 123.47 ± 3.72 |
| **NAHCTrack** | — | 76.64 | 76.77 | 86.53 | 92.15 | 3 | 39.56/11.37 | 51.35 ± 0.50 |

## UA-DETRAC · CDFF-DETR (pruned)

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Det/Trk (ms) | Total (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 77.70 | 76.34 | 91.52 | 91.28 | 24 | 34.37/2.64 | 37.45 ± 0.83 |
| ByteTrack | — | 75.85 | 76.35 | 83.72 | 91.10 | 2 | 28.42/1.29 | 30.12 ± 1.05 |
| OC-SORT | — | 82.54 | 82.34 | 92.04 | 94.60 | 3 | 35.29/3.41 | 39.10 ± 0.62 |
| SFSORT | — | 80.91 | 79.63 | 91.33 | 92.18 | 20 | 32.66/0.78 | 33.88 ± 0.13 |
| Hybrid-SORT | — | 80.86 | 80.83 | 89.49 | 93.52 | 3 | 36.56/5.28 | 42.34 ± 1.71 |
| BoostTrack | — | 78.37 | 78.30 | 87.95 | 92.51 | 13 | 36.48/4.48 | 41.51 ± 1.43 |
| FastTracker | — | 76.18 | 76.68 | 85.57 | 91.97 | 2 | 30.95/1.17 | 32.12 ± 1.10 |
| Deep SORT | Yes | 75.31 | 74.13 | 86.82 | 89.17 | 27 | 36.60/124.91 | 161.99 ± 1.02 |
| BoT-SORT | Yes | 81.14 | 81.20 | 90.42 | 94.39 | 1 | 36.16/136.20 | 172.89 ± 3.43 |
| StrongSORT | Yes | 78.07 | 77.05 | 87.03 | 89.74 | 35 | 35.13/140.15 | 175.75 ± 1.89 |
| StrongSORT++ | Yes | 78.89 | 78.76 | 86.78 | 90.90 | 13 | 35.69/123.34 | 159.50 † |
| Deep OC-SORT | Yes | 82.30 | 82.09 | 91.72 | 94.58 | 8 | 36.71/125.54 | 162.77 ± 3.27 |
| Hybrid-SORT | Yes | 80.11 | 79.00 | 89.92 | 92.03 | 15 | 36.78/128.50 | 165.76 ± 2.16 |
| BoostTrack | Yes | 77.83 | 77.36 | 87.69 | 91.71 | 31 | 37.10/125.60 | 163.20 ± 1.96 |
| TrackTrack | Yes | 80.09 | 80.08 | 88.46 | 92.92 | 3 | 30.88/87.44 | 118.32 ± 4.22 |
| **NAHCTrack** | — | 78.70 | 79.36 | 88.13 | 94.19 | 0 | 35.60/11.31 | 47.33 ± 0.72 |

## RoundaboutHD · CDFF-DETR

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Det/Trk (ms) | Total (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 44.19 | 57.03 | -64.13 | 40.46 | 216 | 37.26/3.75 | 41.28 ± 0.60 |
| ByteTrack | — | 45.06 | 65.12 | -95.15 | 45.69 | 109 | 42.55/7.33 | 50.25 ± 0.65 |
| OC-SORT | — | 50.66 | 70.68 | -62.88 | 47.59 | 123 | 37.92/4.70 | 42.88 ± 0.24 |
| SFSORT | — | 48.94 | 65.39 | -61.25 | 45.70 | 158 | 32.87/0.68 | 33.84 ± 1.16 |
| Hybrid-SORT | — | 43.59 | 66.19 | -137.11 | 40.32 | 132 | 41.17/8.70 | 50.16 ± 1.61 |
| BoostTrack | — | 40.48 | 63.36 | -175.68 | 35.21 | 222 | 39.58/6.29 | 46.15 ± 2.14 |
| FastTracker | — | 48.15 | 67.32 | -63.97 | 49.07 | 81 | 39.62/2.20 | 41.81 ± 0.41 |
| Deep SORT | Yes | 46.17 | 63.11 | -68.66 | 44.21 | 185 | 44.30/270.20 | 314.79 ± 2.94 |
| BoT-SORT | Yes | 51.68 | 72.95 | -66.49 | 50.04 | 78 | 46.73/322.38 | 369.42 ± 5.46 |
| StrongSORT | Yes | 39.96 | 63.49 | -187.82 | 34.41 | 251 | 47.14/325.02 | 372.47 ± 26.84 |
| StrongSORT++ | Yes | 39.23 | 63.21 | -202.45 | 34.17 | 218 | 49.74/417.26 | 467.50 † |
| Deep OC-SORT | Yes | 47.11 | 67.46 | -93.23 | 43.14 | 143 | 42.72/260.81 | 303.81 ± 28.13 |
| Hybrid-SORT | Yes | 45.44 | 70.29 | -129.69 | 43.32 | 168 | 43.27/252.27 | 295.82 ± 2.21 |
| BoostTrack | Yes | 39.59 | 60.76 | -177.04 | 34.27 | 267 | 42.81/260.28 | 303.38 ± 12.39 |
| TrackTrack | Yes | 49.39 | 67.03 | -54.84 | 47.51 | 102 | 39.29/206.56 | 245.85 ± 5.22 |
| **NAHCTrack** | — | 47.72 | 70.32 | -88.13 | 48.50 | 73 | 48.12/73.55 | 122.01 ± 2.00 |

## RoundaboutHD · CDFF-DETR (pruned)

| Tracker | ReID | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Det/Trk (ms) | Total (ms) ↓ |
|:--|:--:|--:|--:|--:|--:|--:|--:|--:|
| SORT | — | 43.92 | 56.32 | -62.42 | 39.98 | 215 | 34.58/3.76 | 38.60 ± 1.46 |
| ByteTrack | — | 44.76 | 65.21 | -103.18 | 45.01 | 110 | 39.60/7.53 | 47.50 ± 0.20 |
| OC-SORT | — | 50.63 | 70.33 | -61.21 | 47.37 | 111 | 34.94/4.83 | 40.03 ± 1.20 |
| SFSORT | — | 48.54 | 65.58 | -67.42 | 44.92 | 149 | 29.77/0.69 | 30.74 ± 1.10 |
| Hybrid-SORT | — | 43.19 | 65.85 | -143.79 | 39.44 | 145 | 37.63/8.04 | 46.00 ± 1.97 |
| BoostTrack | — | 41.10 | 64.07 | -172.69 | 35.86 | 188 | 36.80/6.39 | 43.49 ± 1.76 |
| FastTracker | — | 47.57 | 66.06 | -65.27 | 48.38 | 87 | 35.74/2.29 | 38.04 ± 0.22 |
| Deep SORT | Yes | 45.96 | 62.51 | -67.56 | 43.72 | 183 | 39.67/255.13 | 295.07 ± 10.64 |
| BoT-SORT | Yes | 50.80 | 72.32 | -75.70 | 48.61 | 78 | 42.62/304.76 | 347.66 ± 10.04 |
| StrongSORT | Yes | 40.55 | 63.78 | -182.31 | 34.85 | 225 | 43.13/317.09 | 360.52 ± 15.74 |
| StrongSORT++ | Yes | 39.77 | 62.94 | -191.49 | 34.66 | 194 | 44.28/348.86 | 393.53 † |
| Deep OC-SORT | Yes | 47.94 | 68.92 | -88.15 | 44.21 | 147 | 38.07/243.02 | 281.37 ± 5.90 |
| Hybrid-SORT | Yes | 45.18 | 70.90 | -136.52 | 42.02 | 169 | 39.59/248.64 | 288.51 ± 8.59 |
| BoostTrack | Yes | 41.06 | 63.95 | -173.65 | 35.90 | 222 | 37.94/241.34 | 279.55 ± 6.60 |
| TrackTrack | Yes | 49.33 | 66.68 | -55.95 | 46.96 | 101 | 35.41/196.48 | 231.88 ± 1.90 |
| **NAHCTrack** | — | 47.54 | 70.68 | -93.52 | 48.14 | 71 | 44.54/72.91 | 117.82 ± 2.69 |

## What the stage measurements add

For UA-DETRAC with CDFF-DETR, NAHCTrack minus ByteTrack is **18.10 ms/frame** overall: **8.12 ms** in detection, **9.97 ms** in tracking and approximately **0.006 ms** in the timer gap. The entire total difference therefore cannot be attributed to HC-IoU or CIAN. The fixed-cache factorial ablation measures a different interval and gives an 8.30 ms tracking increment in this setting.

On RoundaboutHD, the original evaluation range includes outputs for unannotated parked vehicles. Every main-table MOTA is negative. The separate [parking-area experiment](supplementary.md#e1-parking-area-evaluation) quantifies the effect of a fixed spatial and stationary-track filter; it does not replace these full-frame results.
