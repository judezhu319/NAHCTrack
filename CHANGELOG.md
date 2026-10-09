# Changelog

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
