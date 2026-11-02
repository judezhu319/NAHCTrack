# Changelog

## 0.3.0 — Sensors manuscript synchronization — 2026-11-02

- Adopted the final common parameters: high-confidence split 0.65, history capacity 16, four self-check samples, competitor support 0.3, observation exponent 64, observation-noise minimum 0.001 and process-noise minimum 0.125. Small-target damping is disabled.
- Made the included ByteTrack baseline exactly match the current neutral factorial configuration. Legacy CHART entry points remain available, but upgrading changes their defaults and resulting trajectories.
- Expanded the comparison to 22 configurations and 88 rows, with AssA, tracker-only timing and the uniform valid-GT-priority RoundaboutHD parking protocol. Archived earlier results under their original settings.
- Published the final 32-row factorial ablation, all 98 sensitivity points and the completed TrackSSM, SU-T and SRITrack aggregates.
- Updated English and Chinese method/3D figures and added the eight-method identity, continuity and spatial-miss illustrations.
- Reconciled detector tables against saved AP/timing/profile records, corrected the Jetson AP subset and retained a coherent six-run replay summary with its earlier parameter scope.
- Verified 85 tests, 2,880 synthetic updates and 1,440 real-cache updates against the formal experiment implementation. Private inputs and checkpoints remain outside the repository.

## 0.2.0 — NAHCTrack manuscript synchronization — 2026-10-29

- Adopted NAHCTrack (Noise-Adaptive and History-Calibrated Tracking) in both homepages, figures and method documentation.
- Added `nahctrack.NAHCTrack`, `python -m nahctrack` and the `nahctrack` console command. Existing CHART imports and commands remain compatible; the tracking algorithm and defaults are unchanged.
- Expanded the comparison to 16 configurations and 64 rows, including FastTracker and TrackTrack, with directly measured stage times and repeat statistics.
- Added the E1 parking-region, E2 sensitivity and E3 noise-replacement results, including alternatives that exceed CIAN in HOTA.
- Updated detector and Jetson tables, preserved distinct historical protocols, and separated completed field demonstration from quantitative replay measurements.
- Replaced the selected paper figures and retained the synthetic demo, tests and third-party license notices.

Detector weights, exported models, raw videos, private caches and manuscript drafts remain outside the release.

## Manuscript revision 31 synchronization — 2026-10-09

- Added the five-detector comparison on both datasets, including seven metrics and a ten-row CSV.
- Aligned compression timing with the historical detector benchmark: 39.27→35.43 ms on UA-DETRAC and 31.14→23.93 ms on RoundaboutHD. These measurements use a different batch from the unchanged complete tracking timings.
- Corrected the RoundaboutHD AP change to −0.50 percentage points using unrounded values.
- Updated the pending field-test protocol to 30 warm-up frames and at least 60 seconds, with stage boundaries, read-to-output latency P95, frame retention and queue policy.
- Retained the method figures, tracking results, ablation and recorded Jetson replay values after comparison with revision 31. Live-camera values and field photographs remain pending.

This update changes documentation and aggregate detector data. The tracker implementation, API, configuration and package version **0.1.0** are unchanged.

## Manuscript revision 29 synchronization — 2026-10-09

- Updated the English and Chinese homepages with the full paper pipeline and revision 29 figures.
- Added the complete 14-configuration tracker comparison, eight-combination ablation and detector compression results as readable tables and CSV files.
- Expanded CIAN and HC-IoU explanations, metric definitions, timing protocols and deployment scope.
- Reported improvements over ByteTrack together with their measured processing-time cost.

The tracker implementation, public API, defaults and package version **0.1.0** are unchanged. The manuscript revision number is not a software version. Previously validated reference tests remain applicable to this documentation update.
