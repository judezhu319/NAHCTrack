# Historical manuscript measurements

The [pre-Sensors tracking archive](pre_sensors_20261029/README.md) retains the October 29 main tables and E1–E4 experiments under their original defaults and evaluation scope. The current 22-configuration comparison, no-damping ablation and parameter curves are in the parent results directory.

The v31 CSV files retain the detector comparison, detector compression and Jetson replay tables shipped with the earlier CHART v31 repository. They document earlier measurement/profiling definitions and are not the latest NAHCTrack manuscript results.

- `v31_detector_comparison.csv`: five detectors on each dataset, ten rows with the original saved precision.
- `v31_detector_compression.csv`: seven original/pruned quantities on each dataset, fourteen rows.
- `v31_jetson_replay.csv`: two older replay summaries, whose stage definitions and P95 values differ from the current manuscript.

Use the files in the parent [results directory](../README.md) for current tables. Do not combine old detector-only times with current detection-plus-tracking totals or infer a new stage time by subtracting measurements from separate runs.

`manuscript_20261029_jetson_replay.csv` records the later manuscript table as written. Its display-period/FPS values (88.89 → 46.85 ms; 11.25 → 21.34 FPS) came from the earlier pair, while GPU/tracking/latency/P95 values came from the six-run experiment. It is a mixed-batch transcription and must not be used as a single paired benchmark. The parent `jetson_replay.csv` uses one coherent set of three runs per mode, with the supporting run-level aggregates in `jetson_replay_runs.csv`.


The archived `manuscript_20261029_detector_comparison.csv`, `manuscript_20261029_detector_compression.csv` and `manuscript_20261029_jetson_backends.csv` preserve the tables before the Sensors synchronization. `sensors_20261101_detector_comparison.csv` is the newer manuscript transcription. The current detector tables use the saved full-validation AP recomputation, directly measured times and separate per-checkpoint resource profiles; see [compression](../../docs/compression.md) for the differences.
