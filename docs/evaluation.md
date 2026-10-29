# Evaluation protocol

[README](../README.md) · [Complete comparison](results.md) · [Supplementary experiments](supplementary.md) · [Reproducibility](reproducibility.md)

The reported results follow the October 2026 NAHCTrack manuscript. The main comparison, factorial ablation and parameter/noise experiments use the original evaluation range. E1 changes the evaluation range in a separate controlled analysis. The synthetic demo is an input/output example and does not generate these benchmark scores.

## Datasets and annotation handling

| Dataset | Evaluated views | Frames | Native resolution | Source rate | Valid boxes | Identities |
|:--|:--|--:|:--|--:|--:|--:|
| UA-DETRAC | MVI_39851, MVI_40131, MVI_40992, MVI_63553 | 6,630 | 960 × 540 | 25 FPS | 30,258 | 299 |
| RoundaboutHD | cam01–cam04, 1,800 frames each | 7,200 | 3840 × 2160 | 15 FPS | 46,546 | 239 |

UA-DETRAC evaluates cars. RoundaboutHD evaluates vehicles as one class, using original zero-based frames 7200–8999 per camera, renumbered locally. The eight views were used during method development; these are internal-validation results rather than a held-out challenge test. Detector-accuracy class scopes and validation sets are separate from tracking evaluation.

UA-DETRAC keeps occluded and truncated car boxes. Its 172 frames without listed targets are evaluated as empty; no static ignore regions are applied. RoundaboutHD has 32 conflicting boxes in 16 frames of cam03 and cam04. They are treated as ignore regions: predictions matched to valid ground truth at IoU 0.5 are retained, then unmatched predictions lying more than half inside a conflict region are discarded.

The RoundaboutHD main tables retain the existing full-frame range, so unannotated parked vehicles outside those conflict regions contribute false positives. All main-table MOTA values are negative. The dataset's original single-camera evaluation removes stationary tracks in parking areas; [E1](supplementary.md#e1-parking-area-evaluation) studies that difference using separately frozen polygons and a stationarity rule. It is a sensitivity analysis with a custom filter, not a claim to reproduce the complete official protocol. The annotation workflow's 900-pixel initial detection-area threshold is not used as an evaluation threshold here.

## Metrics and aggregation

| Metric | Definition and aggregation |
|:--|:--|
| HOTA | Mean over localization thresholds `0.05, 0.10, …, 0.95`, then equal-weight mean across four views |
| DetA, AssA | Mean over the same 19 thresholds and four views, expressed in percent |
| MOTA, IDF1 | Equal-weight mean across four views, expressed in percent |
| IDSW, FP, FN | Count summed across four views |
| Accuracy change | Percentage points, unless explicitly stated as relative percent |

CLEAR and identity metrics use IoU 0.5. At each HOTA threshold, detection accuracy is `TP / (TP + FN + FP)` and association accuracy averages trajectory-association overlap over matched detections. HOTA takes the square root of their product at that threshold, before averaging; it cannot generally be reconstructed from the already averaged DetA and AssA.

MOTA is `1 − (FN + FP + IDSW) / GT`. IDF1 uses a trajectory-level assignment and equals `2 IDTP / (2 IDTP + IDFP + IDFN)`. Macro-averaged rates must not be reconstructed from counts pooled over all views. The E1 tables also retain `HOTA(0)` as a diagnostic; it is not the headline 19-threshold HOTA.

Within a detector setting, methods use the same detections and evaluation rules. NAHCTrack and the matched ByteTrack baseline share thresholds, lifecycle rules and posterior-box output. All ReID-enabled comparisons use the same VeRi-776-pretrained FastReID SBS-R50-IBN vehicle weights, while retaining their own feature-fusion and association policies. Those weights are not distributed in this repository.

## Workstation and full-pipeline timing

The workstation uses Windows 11, an AMD Ryzen 7 6800H CPU, AMD Radeon RX 6800S GPU and 24 GB memory. Detection uses ONNX Runtime DirectML FP32, batch size one and 640 × 640 input. The recorded runtime uses Python 3.10.8 and ONNX Runtime 1.20.1. Training and detector fine-tuning used a separate RTX 4090 environment; the table times are the workstation measurements.

E4 supplies direct stage timings for all 64 configurations in [timing_stages.csv](../results/timing_stages.csv): 60 online configurations with three repeats, plus four full-sequence StrongSORT++ configurations with one run. Of the online configurations, 52 reuse original per-frame stage measurements and eight FastTracker/TrackTrack configurations were measured on 29 October 2026.

| Interval | Included work |
|:--|:--|
| Detection | Preprocessing, detector inference and detection postprocessing |
| Tracking | ReID when used, tracker update and tracking-result formatting |
| Total | Detection, tracking and the measured interval between their timers |

Timing starts with an in-memory native-resolution BGR image. Online intervals exclude decoding, model loading, evaluation, drawing, display and disk writes. Each timed frame executes fresh detection and applicable appearance inference. Historical tracking timers format MOT numeric rows; the eight recent configurations format MOT text rows. These operations are included in their respective tracking intervals.

Each online configuration uses four 20-frame windows after 30 frames of tracker initialization, repeated three times: **240 observations from 80 distinct images**. SD is the sample standard deviation of the three repeat means, not the standard deviation of all 240 per-frame latencies. The historical scripts additionally perform three untimed detector calls per clip.

| Dataset | Sequence | Initialization frames | Timed frames |
|:--|:--|:--|:--|
| UA-DETRAC | MVI_39851 | 680–709 | 710–729 |
| UA-DETRAC | MVI_40131 | 792–821 | 822–841 |
| UA-DETRAC | MVI_40992 | 1050–1079 | 1080–1099 |
| UA-DETRAC | MVI_63553 | 672–701 | 702–721 |
| RoundaboutHD | Each of cam01–cam04 | 870–899 | 900–919 |

The stage gap is retained, not reassigned to detection or tracking: detection + tracking + gap equals total. Its largest configuration mean is 0.541 ms. Stage SDs do not add to total SD. ByteTrack/NAHCTrack paired runs, other historical comparisons and the recent FastTracker/TrackTrack measurements are distinct batches. Recent tests use PyTorch intra/inter-op threads 4/8 and ONNX Runtime 2/1; historical PyTorch settings are mainly 2/1. Time ordering describes the measured runs and does not establish a ranking under identical runtime state.

NAHCTrack's total times remain 51.35/47.33 ms on UA-DETRAC and 122.01/117.82 ms on RoundaboutHD (original/pruned detector). Corresponding rates are 19.5/21.1 and 8.2/8.5 FPS, below the source rates of 25 and 15 FPS. These are complete processing costs for the measured workstation pipeline, not the cost of the standalone tracker API.

## StrongSORT++ offline processing

StrongSORT++ includes full-sequence AFLink/GSI processing over 6,630 UA-DETRAC or 7,200 RoundaboutHD frames for each detector. The table's tracking term combines online tracking and the offline cost amortized over the frame count; both components are retained separately in the CSV. Offline AFLink/GSI includes its necessary result-file reads and writes. Initial loading, decoding, display and saving the intermediate StrongSORT file are excluded.

There is one complete run per configuration, so repeat SD fields are empty. StrongSORT++ participates in mean-frame-processing-cost comparisons, with the offline scope identified. Its value is not causal online latency.

## Fixed-detection experiments

The factorial ablation, E2 sensitivity sweeps and E3 noise replacements time the tracker on fixed detections. They exclude detection and cache reading. In E2/E3 the interval is the tracker call, including the detection-array copy used by that call; it excludes evaluation and output formatting.

E2/E3 use two windows per sequence, centered at one-third and two-thirds of the sequence. Each window has 30 warm-up frames followed by 40 measured frames. Three serial repeats across four sequences give **960 timed frames per configuration**. Mean time is the mean over those frames; SD is the sample SD of the three repeat means. E2 and E3 are separate timing batches. E2's slow second repeat is retained and reported, so small differences between parameter means must be read with their repeat variation. Accuracy uses the full sequences and is evaluated independently from the timing windows.

## Detector and Jetson measurements

The current [detector comparison](compression.md) reports three UA-DETRAC detector configurations with 640 × 640, batch-one FP32 inference and preprocessing/inference/postprocessing timing. The earlier ten-row v31 benchmark is retained only in the [archive](../results/archive/README.md). Do not subtract a detector-only benchmark from a different complete-pipeline run to estimate tracker time.

The [Jetson backend experiment](deployment.md) and replay scheduling experiment use different workloads and measurement boundaries. Detector backend timing covers preprocessing, host/device transfer and synchronized network execution. Replay measures display period and read-to-output latency separately. The current replay summary uses three runs per mode from one experiment: output throughput is 11.43 → 20.31 FPS, mean display period is 87.59 → 49.25 ms, and mean read-to-output latency is 87.39 → 98.36 ms. FPS is averaged over the three per-run reciprocal periods; these are separate statistics. The mixed-batch paper transcription is archived and is not used as the current paired result.
