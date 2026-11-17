# Experiment data

These exports accompany the November 17, 2026 manuscript.

| File | Rows | Content |
|:--|--:|:--|
| [tracker_comparison.csv](tracker_comparison.csv) | 92 | 23 configurations × four settings, with manuscript-rounded accuracy and measured tracker time |
| [ablation.csv](ablation.csv) | 32 | Eight A/B/C combinations × four settings |
| [qr_ablation.csv](qr_ablation.csv) | 16 | Neutral, Q-only, R-only and Q+R with B/C enabled |
| [sensitivity.csv](sensitivity.csv) | 98 | Eight parameter sweeps on the two pruned-detector settings |
| [observation_control.csv](observation_control.csv) | 8 | Adaptive observation noise versus the high-confidence fixed-noise control |
| [mot20_comparison.csv](mot20_comparison.csv) | 6 | Five local MOT20 comparisons and the FACT literature reference, with missing values left blank |
| [parking_protocol.json](parking_protocol.json) | — | RoundaboutHD parking polygons and evaluation-only rules |

`ua` and `roundhd` identify the two vehicle datasets, and `cdff` and `prune` identify the original and pruned detectors. Vehicle accuracy uses 3,204 UA-DETRAC frames and 3,600 RoundaboutHD frames. Each scene starts with empty tracker state. HOTA and AssA average 19 localization thresholds within each scene, then four scenes equally. MOTA and IDF1 use equal scene means. IDSW, FP and FN are summed. `HOTA(0)` is retained as a diagnostic. Local MOT20 runs use combined-sequence TrackEval aggregation. The FACT row is quoted from its paper and identified by `result_source=literature_reported`; its unavailable AssA and time are blank, and it is not part of the shared local experiment.

`value_status=manuscript_reported_rounded` marks the main table display values. Component, Q/R, control and sensitivity exports retain the saved aggregate precision. Extra decimal places describe the stored output precision. Main-table and component times retain completed same-configuration measurements from their original measurement segments. SUSHI includes amortized offline sequence processing. See the [evaluation protocol](../docs/evaluation.md) for the measurement boundary.

The [RoundaboutHD guide](../docs/roundabout_reproduction.md) reproduces the original-detector ByteTrack and NAHCTrack accuracy rows using the existing release bundle and its selected second half. Detector weights and data assets are provided through the linked Releases.
