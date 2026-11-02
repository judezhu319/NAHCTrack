# Supplementary experiments

[README](../README.md) · [Main comparison](results.md) · [Component ablation](ablation.md) · [Measurement protocol](evaluation.md)

The current release adds the final-parameter sensitivity curves, the complete no-damping ablation and the completed TrackSSM/SU-T/SRITrack comparison. Earlier E1–E4 experiments remain available as historical controls with their original parameter and evaluation scope.

## Final-parameter sensitivity

The [98-row export](../results/sensitivity.csv) contains 49 plotted values on each of two datasets with pruned CDFF-DETR. The eight one-at-a-time sweeps reuse the same fixed center. They comprise 42 unique configurations per dataset, including the center: 328 new full-sequence runs and eight reused center sequences. There is no reranking or retuning of the working point after removing small-target damping.

| Parameter | Fixed center | Evaluated values |
|:--|--:|:--|
| `track_thresh` | 0.65 | 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75 |
| `gamma` | 64 | 8, 16, 24, 32, 48, 64, 96 |
| `r_min` | 0.001 | 1/3000, 0.001, 0.003, 0.01, 0.03, 0.1 |
| `q_min` | 0.125 | 0.0625, 0.125, 0.25, 0.5, 1, 1.5, 2 |
| `match_thresh` | 0.8 | 0.6, 0.7, 0.75, 0.8, 0.85, 0.9 |
| `hist_cap` | 16 | 8, 16, 24, 32, 48 |
| `s_compete` | 0.3 | 0.2, 0.3, 0.4, 0.5, 0.6, 0.7 |
| `n_selfcheck` | 4 | 1, 2, 3, 4, 5 |

The fixed center has HOTA 82.8299 on UA-DETRAC and 76.4607 on RoundaboutHD, an equal-dataset mean of 79.6453. This center is best or tied best in six of the eight mean-HOTA sweeps. `q_min=0.0625` improves the mean by 0.00036 points over the retained 0.125; `n_selfcheck=3` improves it by 0.00159 points over the retained 4. These curves support local stability, not the claim that all eight chosen values are individually optimal.

The mean-HOTA ranges across the eight grids are 1.71487 points (`track_thresh`), 1.57869 (`gamma`), 1.27983 (`r_min`), 0.02203 (`q_min`), 1.34651 (`match_thresh`), 0.53359 (`hist_cap`), 0.00165 (`s_compete`) and 0.10708 (`n_selfcheck`). Dataset-specific values and all count changes remain in the CSV. These are accuracy sweeps; diagnostic parallel-run time is not reported as benchmark latency.

## Completed 2026 comparisons

The [12-row original-precision export](../results/new_2026_trackers.csv) records TrackSSM, SU-T and SRITrack under both datasets and detectors. It comes from 48 complete accuracy runs and 36 serial timing jobs, with 240 timed observations per aggregated setting. The [main table](../results/tracker_comparison.csv) integrates them with the other 19 configurations, yielding 88 rows.

TrackSSM and SU-T are configured without ReID. SRITrack uses the common vehicle ReID model and its online branch. The local continuity example ties NAHCTrack with TrackSSM; the FN maps show fewer SRITrack misses than NAHCTrack in the selected windows. Their full-sequence metrics and these local observations answer different questions.

## Earlier controls

The [pre-Sensors archive](../results/archive/pre_sensors_20261029/README.md) contains the former 16-configuration full-frame comparison, stationary-track parking filter, six-parameter sensitivity sweeps, five-way noise replacement and full detection-plus-tracking measurements. They used the previous defaults and cannot substitute for current-parameter controls.

The current parking protocol differs from the archived E1 experiment: it protects valid-GT matches and ignores remaining predictions per frame, rather than selecting stationary trajectories by ID, duration and displacement. This is an evaluation-only change. Complete detector inputs and tracker outputs are retained during tracking.
