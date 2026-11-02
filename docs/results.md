# Tracker comparison

[README](../README.md) · [Evaluation protocol](evaluation.md) · [Component ablation](ablation.md) · [Supplementary experiments](supplementary.md)

The November 2026 Sensors manuscript compares **22 tracker configurations** with two detectors on two datasets. The [88-row comparison](../results/tracker_comparison.csv) contains HOTA, AssA, MOTA, IDF1, IDSW and tracker-only processing time. It includes SparseTrack, MotionTrack, ConfTrack, TrackSSM, SU-T and SRITrack. Values retain the manuscript's two-decimal reporting precision; the [data notes](../results/README.md) identify full-precision experiment exports.

<img src="../assets/comparison.png" alt="Identity switches, HOTA and IDF1 across four dataset–detector settings" width="100%">

## NAHCTrack and its ByteTrack baseline

| Dataset | Detector | Method | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | Tracking ms/frame ↓ |
|:--|:--|:--|--:|--:|--:|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | ByteTrack | 74.59 | 74.85 | 83.78 | 90.77 | 5 | 2.11 |
| UA-DETRAC | CDFF-DETR | NAHCTrack | 80.96 | 80.98 | 90.70 | 94.08 | 2 | 13.14 |
| UA-DETRAC | Pruned | ByteTrack | 77.01 | 77.86 | 85.97 | 93.10 | 2 | 1.95 |
| UA-DETRAC | Pruned | NAHCTrack | 82.83 | 83.38 | 91.45 | 95.78 | 0 | 13.22 |
| RoundaboutHD | CDFF-DETR | ByteTrack | 67.60 | 65.79 | 72.38 | 77.01 | 102 | 5.14 |
| RoundaboutHD | CDFF-DETR | NAHCTrack | 76.60 | 75.82 | 79.91 | 82.89 | 67 | 36.26 |
| RoundaboutHD | Pruned | ByteTrack | 67.66 | 66.11 | 72.19 | 76.85 | 95 | 4.15 |
| RoundaboutHD | Pruned | NAHCTrack | 76.46 | 75.69 | 79.83 | 82.41 | 69 | 36.13 |

NAHCTrack reduces the combined switch count from **204 to 138 (32.4%)**. HOTA improves by 5.82–9.00 percentage points, IDF1 by 2.68–5.88 points and MOTA by 5.48–7.64 points. These comparisons use the current common-threshold ByteTrack baseline, not the earlier 0.45-threshold historical baseline.

Among the 22 configurations, NAHCTrack ranks in the top two for IDSW in all four settings. With the pruned detector on UA-DETRAC, it leads HOTA, AssA and IDF1 and is the only configuration with zero identity switches. With the original detector, its IDF1 and IDSW rank second. On RoundaboutHD it leads HOTA, AssA and IDF1 under both detectors; MotionTrack has fewer switches (55/56 versus 67/69), while SparseTrack and TrackSSM have higher MOTA. NAHCTrack's MOTA ranks third there.

The table's 13.14–36.26 ms values measure tracking, including output-row construction, and **exclude detection**. They are 81.7–85.4% lower than the fastest ReID-enabled configuration in the corresponding reported setting. They are not complete-video FPS values. [Direct NAHCTrack stage measurements](../results/nahctrack_stages.csv) separately retain detection and total processing time.

## Interpreting the visual examples

The manuscript's eight-row examples illustrate different aspects of tracking. In the two occlusion windows, NAHCTrack preserves one identity while ByteTrack and SU-T change identity. In the [continuity windows](../results/coverage_windows.csv), NAHCTrack's longest same-ID runs are 140 frames on UA-DETRAC and 119 on RoundaboutHD, compared with ByteTrack's 130 and 104; TrackSSM ties NAHCTrack in both windows.

The spatial FN/GT maps answer a coverage question, not an identity-ranking question. NAHCTrack records 167 and 72 missed observations in the [displayed windows](../results/heatmap_windows.csv), versus ByteTrack's 272 and 185, reductions of 38.6% and 61.1%. SRITrack records fewer misses (92 and 66) in these same windows. A selected visual example does not imply that one method leads every metric or every scene.

Full-sequence rates are equal-weight means over four views. HOTA and AssA first average 19 localization thresholds within each view; IDSW is summed. RoundaboutHD uses the current valid-GT-priority parking-ignore evaluation. The [protocol](evaluation.md) gives the exact scope, method configurations and timing boundaries.
