# Reported experiment data

These CSV files transcribe the aggregate experiments presented in manuscript revision 31. They do not contain videos, annotations, detection caches or model weights. Revision 31 expands the detector comparison; the tracking, ablation and recorded-video deployment results retain their existing measurements.

| File | Rows | Scope |
|:--|--:|:--|
| [`paper_summary.csv`](paper_summary.csv) | 8 | ByteTrack and CHART, two datasets and two detectors |
| [`tracker_comparison.csv`](tracker_comparison.csv) | 56 | All 14 tracker configurations, with ReID and timing-scope labels |
| [`ablation.csv`](ablation.csv) | 32 | All eight module combinations in four settings |
| [`detector_compression.csv`](detector_compression.csv) | 14 | Seven detector quantities for each dataset |
| [`detector_comparison.csv`](detector_comparison.csv) | 10 | Five detectors on two datasets, with seven unrounded quantities and benchmark labels |
| [`jetson_replay.csv`](jetson_replay.csv) | 2 | Paired serial and overlapped recorded-video deployment |

HOTA, AssA, MOTA and IDF1 are percentages macro-averaged across four sequences or camera views. IDSW is summed. Delta values in percentage points differ from relative percentage changes. Native resolutions and detector input sizes are documented separately in the [evaluation protocol](../docs/evaluation.md).

`tracker_comparison.csv` uses `reid` to distinguish the appearance-enabled Hybrid-SORT and BoostTrack configurations from their motion-only versions. Its `time_ms` includes detection and tracking. StrongSORT++ is explicitly labeled as a full-sequence AFLink/GSI cost; the other entries use the online clip protocol. ByteTrack and CHART share paired timing blocks, while other online UA-DETRAC methods use earlier measurements on the same machine and clips.

`detector_comparison.csv` retains the unrounded v31 values. Parameters are in millions, operations in billions, checkpoint sizes in MiB, AP50/AP in percent, detector time in milliseconds and detector rate in FPS. The `benchmark_input`, `observations` and `timing_scope` columns identify the common `640x640`, 240-observation historical detector benchmark. Rate is `1000 / mean time_ms`. The 14-row compression CSV presents rounded original/pruned values and changes computed from unrounded values. RoundaboutHD AP changes by −0.50 percentage points.

Detector accuracy retains native validation preprocessing, including `672 × 384` rectangular YOLO input versus `640 × 640` DETR input on RoundaboutHD. Resources and timing use `640 × 640` for all five detectors. UA-DETRAC AP uses saved four-class checkpoint validation; RoundaboutHD AP averages car and truck over 3,600 validation images.

Detector timing includes preprocessing, inference and detection postprocessing, and excludes the tracker. Its historical benchmark batches differ from the later complete tracking-pipeline batches. Jetson timing includes decoding and display, so neither should be substituted for the workstation's complete detection-plus-tracking time. See [compression](../docs/compression.md) and [deployment](../docs/deployment.md) for the individual measurement boundaries.
