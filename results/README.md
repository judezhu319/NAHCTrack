# Reported experiment data

These CSV files transcribe the aggregate experiments presented in manuscript revision 29. They do not contain videos, annotations, detection caches or model weights.

| File | Rows | Scope |
|:--|--:|:--|
| [`paper_summary.csv`](paper_summary.csv) | 8 | ByteTrack and CHART, two datasets and two detectors |
| [`tracker_comparison.csv`](tracker_comparison.csv) | 56 | All 14 tracker configurations, with ReID and timing-scope labels |
| [`ablation.csv`](ablation.csv) | 32 | All eight module combinations in four settings |
| [`detector_compression.csv`](detector_compression.csv) | 14 | Seven detector quantities for each dataset |
| [`jetson_replay.csv`](jetson_replay.csv) | 2 | Paired serial and overlapped recorded-video deployment |

HOTA, AssA, MOTA and IDF1 are percentages macro-averaged across four sequences or camera views. IDSW is summed. Delta values in percentage points differ from relative percentage changes. Native resolutions and detector input sizes are documented separately in the [evaluation protocol](../docs/evaluation.md).

`tracker_comparison.csv` uses `reid` to distinguish the appearance-enabled Hybrid-SORT and BoostTrack configurations from their motion-only versions. Its `time_ms` includes detection and tracking. StrongSORT++ is explicitly labeled as a full-sequence AFLink/GSI cost; the other entries use the online clip protocol. ByteTrack and CHART share paired timing blocks, while other online UA-DETRAC methods use earlier measurements on the same machine and clips.

Detector compression timing excludes the tracker. Jetson timing includes decoding and display, so neither should be substituted for the workstation's complete detection-plus-tracking time. See [compression](../docs/compression.md) and [deployment](../docs/deployment.md) for the individual measurement boundaries.
