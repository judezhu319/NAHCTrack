# Pre-Sensors tracking experiments

These files preserve the repository's October 29 tracking release before final parameter selection, removal of small-target damping and the common RoundaboutHD per-frame parking-ignore protocol.

- `tracker_comparison.csv` and `paper_summary.csv`: 16 configurations and the former paired baseline; full-frame RoundaboutHD evaluation.
- `ablation.csv`: former A/B/C working point, including the 0.45 high-confidence split and small-target damping.
- `sensitivity.csv`: earlier six-parameter sweeps around that working point.
- `noise_ablation.csv`: five noise schemes with association fixed at the earlier settings. These are historical controls, not final-parameter noise ablations.
- `parking_original.csv`, `parking_filtered.csv`, `parking_protocol.json`: original E1 stationary-track selection, using duration/displacement/trajectory-inside-polygon conditions. This differs from the current valid-GT-priority per-frame rule.
- `timing_stages.csv`: direct detection-plus-tracking measurements for the earlier 16 configurations, including separate offline costs and repeat statistics.

Use the [current result directory](../../README.md) for the November Sensors comparison. Equal method names across releases do not imply identical defaults, detector versions or evaluation scope.
