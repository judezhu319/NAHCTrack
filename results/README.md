# Reported experiment data

The current tracking tables follow the November 2026 Sensors manuscript and completed final-parameter experiments. They contain aggregate results, not source videos, private annotations, detection caches, checkpoints or local file paths. NAHCTrack is the current name of the method previously released as CHART.

| File | Rows | Scope |
|:--|--:|:--|
| [paper_summary.csv](paper_summary.csv) | 8 | Current ByteTrack/NAHCTrack paired rows; manuscript-rounded accuracy and tracker-only time |
| [tracker_comparison.csv](tracker_comparison.csv) | 88 | All 22 configurations in four settings; manuscript-rounded values |
| [tracking_timing.csv](tracking_timing.csv) | 88 | The same table's tracking times and online/offline scope |
| [nahctrack_stages.csv](nahctrack_stages.csv) | 4 | No-damping NAHCTrack direct stage means; original aggregate precision |
| [new_2026_trackers.csv](new_2026_trackers.csv) | 12 | TrackSSM, SU-T and SRITrack full-precision accuracy and timing means |
| [ablation.csv](ablation.csv) | 32 | Eight component combinations; current full-precision accuracy and factorial timing |
| [sensitivity.csv](sensitivity.csv) | 98 | Eight fixed-center parameter sweeps under two datasets; accuracy only |
| [coverage_windows.csv](coverage_windows.csv) | 16 | Eight methods' local coverage and longest same-ID runs in the two displayed windows |
| [heatmap_windows.csv](heatmap_windows.csv) | 16 | Eight methods' FN/GT counts in the two displayed spatial windows |
| [detector_comparison.csv](detector_comparison.csv) | 6 | Separate detector AP and measured detector-only timing; see [compression](../docs/compression.md) |
| [detector_compression.csv](detector_compression.csv) | 14 | Detector resource quantities, with scope and source status |
| [jetson_backends.csv](jetson_backends.csv) | 12 | Six inference configurations under each dataset |
| [jetson_replay.csv](jetson_replay.csv) | 2 | Coherent three-run summaries for serial and overlapped replay |
| [jetson_replay_runs.csv](jetson_replay_runs.csv) | 6 | Per-run replay aggregates supporting the summary |

`ua` and `roundhd` identify UA-DETRAC and RoundaboutHD. `cdff` and `prune` identify original and pruned CDFF-DETR. The [current parking protocol](parking_protocol.json) includes frozen polygons and the valid-GT-priority per-frame rule.

## Accuracy and source precision

HOTA, AssA, MOTA and IDF1 are percentages macro-averaged over four views. HOTA/AssA average 19 localization thresholds within a view first. IDSW, FP and FN are summed. `HOTA(0)` is an additional diagnostic and not the headline HOTA.

`value_status=manuscript_reported_rounded` identifies the current manuscript's display values. All 88 main-table rows are such transcriptions, including their tracker times; they are not newly generated measurements from this repository. The baseline/NAHC accuracy was cross-checked against the current full-precision factorial export, and the new three methods against their completed experiment export. Original-precision values in the other named exports retain the saved aggregate digits without implying that every digit is experimentally significant.

The paired ByteTrack accuracy now equals the neutral A/B/C-off configuration at a 0.65 high-confidence threshold. The former 0.45-threshold baseline and full-frame RoundaboutHD protocol remain archived. SparseTrack, MotionTrack and ConfTrack retain their historical comparison results; the formal new-three-method handoff confirms canonical inputs for TrackSSM, SU-T and SRITrack.

## Time boundaries

`tracking_ms` excludes detection and includes the configured appearance inference, association, state/lifecycle update and output-row construction. StrongSORT++ includes full-sequence AFLink/GSI amortization and is marked separately. These are not end-to-end video FPS values.

`nahctrack_stages.csv` retains 240 observations and three repeats per setting. Its adjacent timers satisfy detection + tracking = total. Image decoding, initialization, disk writes, evaluation and visualization are excluded. The new-three-method export uses the same number of observations and repeats. Detector-only timings use independent runs and must not be combined with these stages to invent a measured pipeline time.

`ablation.csv` labels the timing batch: CIAN-enabled A/AB/AC/ABC use the no-damping repeat measurements; unaffected baseline/B/C/BC use the existing factorial run. ABC reuses main NAHCTrack observations. The RoundaboutHD/CDFF baseline is 4.36 ms in this factorial batch versus 5.14 ms in the main manuscript table. Do not overwrite one with the other.

The coherent Jetson replay CSV uses the same three runs per mode for all statistics. It gives 11.43 → 20.31 FPS. The manuscript's mixed-batch 11.25 → 21.34 FPS transcription remains archived. See [deployment](../docs/deployment.md) for timing definitions.

## Historical versions

The [archive](archive/README.md) preserves the earlier v31 resource tables, October 29 E1–E4 and original-parameter results. Historical files are explicitly separated from current defaults and evaluation scope. They must not be merged by tracker name alone.
