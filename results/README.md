# Experiment data

These files contain the experimental results reported in the final English manuscript.

| File | Rows | Content |
|:--|--:|:--|
| [detector_comparison.csv](detector_comparison.csv) | 6 | Table 2. Detector accuracy, complexity, weight size and detection speed on each vehicle dataset |
| [tracker_comparison.csv](tracker_comparison.csv) | 92 | Tables 3–4. Tracking metrics and tracking-only runtime for 23 trackers in four dataset–detector settings |
| [ablation.csv](ablation.csv) | 32 | Table 5. Eight A/B/C combinations × four settings |
| [qr_ablation.csv](qr_ablation.csv) | 16 | Table 6. Neutral, Q-only, R-only and Q+R with B/C enabled |
| [sensitivity.csv](sensitivity.csv) | 98 | Eight parameter sweeps on the two pruned-detector settings |
| [observation_control.csv](observation_control.csv) | 8 | Adaptive observation noise versus the high-confidence fixed-noise control |
| [mot20_comparison.csv](mot20_comparison.csv) | 6 | Table 7. Five local MOT20 comparisons and the FACT literature reference |
| [jetson_detector.csv](jetson_detector.csv) | 12 | Table 8. Six inference configurations per dataset on Jetson, including accuracy, time, size, memory and energy |
| [jetson_scheduling.csv](jetson_scheduling.csv) | 7 | Table 9. Serial and inter-frame scheduling on the same video, with changes relative to serial execution |
| [parking_protocol.json](parking_protocol.json) | — | RoundaboutHD parking polygons and evaluation-only rules |

`ua` and `roundhd` identify the two vehicle datasets, and `cdff` and `prune` identify the original and pruned detectors. Vehicle accuracy uses 3,204 UA-DETRAC frames and 3,600 RoundaboutHD frames. Each scene starts with empty tracker state. HOTA and AssA average 19 localization thresholds within each scene, then four scenes equally. MOTA and IDF1 use equal scene means. IDSW, FP and FN are summed. `HOTA(0)` is retained as a diagnostic. Local MOT20 runs use combined-sequence TrackEval aggregation. The FACT row is quoted from its paper and identified by `result_source=literature_reported`; its unavailable AssA and time are blank, and it is not part of the shared local experiment.

`value_status=manuscript_reported_rounded` marks the main table display values. Component, Q/R, control and sensitivity exports retain the saved aggregate precision. Extra decimal places describe the stored output precision. Main-table and component times retain completed same-configuration measurements from their original measurement segments. SUSHI includes amortized offline sequence processing. See the [evaluation protocol](../docs/evaluation.md) for the measurement boundary.

Table 2 reports detector weight sizes for the benchmarked models. Table 8 reports the size of each serialized model or engine on Jetson and evaluates a separate validation subset. Table 9 measures display throughput and latency for the full video pipeline. See the [protocol](../docs/evaluation.md#hardware-and-timing) for the measurement boundaries.

The [RoundaboutHD guide](../docs/roundabout_reproduction.md) reproduces the original-detector ByteTrack and NAHCTrack accuracy rows using the RoundaboutHD subset and the released 12.3M-parameter CDFF-DETR model.
