# Reported experiment data

These aggregate tables follow the NAHCTrack manuscript and completed E1–E4 experiments dated 29 October 2026. The replay table additionally corrects a mixed-batch manuscript summary using the existing six-run measurements. They contain no source videos, annotations, detection caches, checkpoints or local file paths. NAHCTrack is the current name of the method previously released as CHART.

| File | Rows | Scope and numeric precision |
|:--|--:|:--|
| [paper_summary.csv](paper_summary.csv) | 8 | ByteTrack and NAHCTrack in four settings; paper-rounded accuracy and original stage-time precision |
| [tracker_comparison.csv](tracker_comparison.csv) | 64 | All 16 configurations; paper-rounded accuracy, direct detection/tracking/total times and repeat SD |
| [timing_stages.csv](timing_stages.csv) | 64 | Original aggregate time precision, including online tracking, offline AFLink/GSI, gaps, repeat counts and batch labels |
| [ablation.csv](ablation.csv) | 32 | Eight component combinations in four settings; manuscript-rounded accuracy and fixed-cache tracking time |
| [parking_original.csv](parking_original.csv) | 32 | E1 full-frame RoundaboutHD reference results at original aggregate precision |
| [parking_filtered.csv](parking_filtered.csv) | 32 | E1 fixed parking-area/stationary-track filtering, original aggregate precision |
| [sensitivity.csv](sensitivity.csv) | 70 | E2 six one-at-a-time sweeps; original precision for accuracy, mean time and repeat SD |
| [noise_ablation.csv](noise_ablation.csv) | 10 | E3 five noise schemes on two datasets, including all comparison outcomes |
| [detector_comparison.csv](detector_comparison.csv) | 3 | Latest manuscript UA-DETRAC detector table; rounded reported values |
| [detector_compression.csv](detector_compression.csv) | 7 | Latest manuscript original/pruned UA-DETRAC quantities and reported changes |
| [jetson_backends.csv](jetson_backends.csv) | 12 | Six inference configurations on two datasets; latest manuscript rounded values |
| [jetson_replay.csv](jetson_replay.csv) | 2 | Coherent three-run means and sample SD for serial/overlapped replay, recomputed from the 21 October measurements |
| [jetson_replay_runs.csv](jetson_replay_runs.csv) | 6 | Per-run aggregate statistics supporting the replay mean/SD and FPS |

[parking_protocol.json](parking_protocol.json) supplies the frozen E1 polygons and selection rule. Dataset names `UA`/`ua` mean UA-DETRAC and `RHD`/`roundhd` mean RoundaboutHD; detector labels `cdff` and `prune` mean CDFF-DETR and pruned CDFF-DETR. `method_key` in the timing table retains internal experiment identifiers: `unified_joint_v1` denotes NAHCTrack, and historical identifiers ending in `osnet` do not specify the actual appearance weights. ReID comparisons use the shared vehicle SBS-R50-IBN weights described in the [evaluation protocol](../docs/evaluation.md).

HOTA, AssA, MOTA and IDF1 are percentages macro-averaged across four sequences/views. IDSW, FP and FN are summed. Differences in accuracy are percentage points. E1 also retains diagnostic HOTA(0), which is distinct from the main HOTA averaged over 19 localization thresholds. Numeric columns exported from experiment summaries retain their available digits; this does not imply measurement accuracy at every printed decimal.

## Timing fields

`time_ms` in the comparison and `total_ms` in the timing table are average frame-processing costs. Detection includes preprocessing, inference and postprocessing. Tracking includes applicable ReID, tracker update and result formatting. The online interval excludes image decoding, model loading, display and disk writes. `tracking_ms` includes offline AFLink/GSI only for StrongSORT++; `tracking_online_ms` and `offline_aflink_gsi_ms` preserve the split. `reid_ms` is a component already included in tracking, not an additional term. Detection + tracking + `timer_gap_mean_ms` equals total.

The 60 online configurations have 240 observations each (80 distinct images × 3 repeats). `*_repeat_sd_ms` is the sample SD of the three repeat means, not per-frame jitter. The four StrongSORT++ configurations have one full-sequence run; SD cells are deliberately empty. `batch`/`measurement_batch` records separate measurement batches. Different thread/session settings prevent interpreting tiny cross-batch differences as strict algorithm speed rankings.

E2/E3 `track_ms` measures the tracker call on fixed detections, excluding detection, cache reading and output formatting. `track_ms_std` is the sample SD of three repeat means. Each configuration has 960 timed frames. The two experiments have independent timing batches; compare variants within the same experiment. E2 default rows appear in all six parameter sweeps and reuse the same run, rather than six independent measurements.

## Manuscript-reported detector and deployment values

`value_status=manuscript_reported_rounded` identifies values transcribed from the latest manuscript tables. These are not a fresh benchmark generated by this repository. The detector table reports 55.1 → 39.7 GFLOPs, whereas the older saved profiler reported 58.336 → 39.710 GFLOPs with its own profiling setup. Their source/settings reconciliation remains open; the repository keeps the two records separate and does not claim that the current pair was recomputed from the old profiler. See [compression](../docs/compression.md).

The current replay table uses the same three runs per mode for every statistic: 30 warm-up frames, 180 timed frames and 179 display intervals per run. Its `value_status` is `recomputed_three_run_summary`. Each mean/SD is calculated over three per-run statistics; FPS is the mean of each run's reciprocal mean period. Thus 11.43 → 20.31 FPS is not obtained by taking the reciprocal of the already averaged period. `*_repeat_sd` fields are sample SDs across the three runs, including when the per-run statistic is P95.

The [archive](archive/README.md) retains earlier v31 detector/replay tables and the October manuscript replay transcription. The latter mixed older display-period/FPS values with newer GPU/tracking/latency statistics; it is retained as a historical document record, not as a coherent performance comparison. See [deployment](../docs/deployment.md) for the corrected result.

For the full protocols and interpretation, see [evaluation](../docs/evaluation.md), [component ablation](../docs/ablation.md) and [supplementary experiments](../docs/supplementary.md).
