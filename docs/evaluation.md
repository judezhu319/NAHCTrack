# Evaluation protocol

[README](../README.md) · [Results](results.md) · [Ablation](ablation.md) · [Reproducibility](reproducibility.md)

The current tables follow the November 2026 Sensors manuscript and the completed no-small-target-damping experiments. The included synthetic demonstration exercises the API and does not generate benchmark scores.

## Datasets

| Dataset | Evaluated views | Frames | Native resolution | Source rate | Valid boxes | Identities |
|:--|:--|--:|:--|--:|--:|--:|
| UA-DETRAC | MVI_39851, MVI_40131, MVI_40992, MVI_63553 | 6,630 | 960 × 540 | 25 FPS | 30,258 | 299 |
| RoundaboutHD | cam01–cam04, 1,800 frames each | 7,200 | 3840 × 2160 | 15 FPS | 46,546 | 239 |

UA-DETRAC evaluates cars, including occluded and truncated boxes. Its 172 frames without listed targets are evaluated as empty frames; no static parking polygons are applied. RoundaboutHD evaluates vehicles as one class, using original zero-based frames 7200–8999 per camera, renumbered locally. These eight views were used during method development and parameter selection; the results are internal validation, not a held-out challenge submission. Detector AP uses separate image sets and class scopes.

## RoundaboutHD evaluation range

The current main comparison, ablation and sensitivity sweeps use `roundhd_valid_gt_priority_frame_parking_ignore_v1`. Tracking receives the full detections and produces unfiltered trajectories. The filter is applied only before evaluation:

1. Keep every valid GT observation; 32 conflicting boxes in 16 frames of cam03/cam04 remain ignore regions.
2. At each frame, protect predictions assigned one-to-one to valid GT by Hungarian matching at IoU ≥ 0.5.
3. Ignore unprotected predictions whose centers lie inside or on a frozen parking polygon, or whose overlap with a conflicting-GT box exceeds half of the prediction area.

The [protocol JSON](../results/parking_protocol.json) includes all polygons in original-image coordinates. No track ID, minimum duration or displacement threshold selects predictions. The resulting arrays are shared by HOTA, CLEAR and identity evaluation. This is the experiment's explicit custom protocol, not a claim to reproduce every part of the official evaluator. Earlier full-frame and stationary-track-filter results are in the [archive](../results/archive/README.md) and must not be mixed with current tables.

## Metrics and aggregation

| Metric | Aggregation |
|:--|:--|
| HOTA, DetA, AssA | Mean over IoU thresholds 0.05, 0.10, …, 0.95, then equal-weight mean over four views |
| MOTA, IDF1 | Equal-weight mean over four views, in percent; matching IoU 0.5 |
| IDSW, FP, FN | Sum over four views |
| Accuracy difference | Percentage points unless explicitly marked as relative percent |

HOTA takes the square root of detection accuracy × association accuracy at each threshold before averaging. It cannot generally be reconstructed from the averaged DetA and AssA. Likewise, macro-averaged MOTA and IDF1 cannot be reconstructed from counts pooled over all views.

## Compared configurations

There are 22 configurations: 12 without ReID and 10 with ReID. The current ByteTrack row uses the same 0.65 high-confidence split as NAHCTrack with A/B/C disabled, matching the current factorial baseline's accuracy. Other trackers retain their evaluated configurations. Small-target process-noise damping is disabled in current NAHCTrack (`small_q_damp=1`).

ReID-enabled configurations use VeRi-776 FastReID SBS-R50-IBN vehicle features, with their own association and fusion policies. TrackSSM uses the authors' MOT17 motion-network weights and no ReID; SU-T uses the official SUT_UKF branch without ReID; SRITrack uses its online association and camera-motion compensation with the shared vehicle ReID model, without sports-domain PTA retraining. No model weights are distributed here.

The latest three methods use the canonical detector inputs and evaluation protocol. The retained SparseTrack, MotionTrack and ConfTrack accuracy results are historical experiment records; the release does not assert bitwise detector equivalence across every backend used for all 22 configurations.

## Workstation and timing

The workstation has an AMD Ryzen 7 6800H CPU, AMD Radeon RX 6800S GPU and 24 GB RAM, running Windows 11, Python 3.10.8 and ONNX Runtime 1.20.1. Detection uses DirectML FP32, 640 × 640 input and batch size one. Training and detector fine-tuning used a separate RTX 4090 environment.

The current main table reports **tracker-only ms/frame**: applicable online ReID inference, motion prediction, association, state/lifecycle update and construction of MOT output rows. It excludes detector execution, image reading, model initialization, evaluation filtering, visualization and disk output. In fresh-detection measurements, every measured frame still runs the detector before the tracking timer. ReID includes crop preparation, network execution and feature normalization.

Current NAHCTrack and new-three-method measurements use 30 initialization frames and 20 timed frames in each of four sequences, with three serial repetitions: 240 observations per dataset–detector configuration. The new three methods comprise 36 timing jobs and 2,880 observations. Their accuracy results cover all 48 method–detector–sequence runs. NAHCTrack's no-damping run and comparison baselines come from separate batches; small differences between batches are not controlled causal effects.

The [main timing table](../results/tracking_timing.csv) preserves manuscript-rounded values. [NAHCTrack stage means](../results/nahctrack_stages.csv) and [new-method means](../results/new_2026_trackers.csv) retain original aggregate precision. On NAHCTrack, total in-memory detection-plus-tracking time is 52.08/47.07 ms on UA-DETRAC and 74.92/70.84 ms on RoundaboutHD (original/pruned detector). These intervals exclude decoding and display. A detector-only benchmark from another run must not be added to tracker time to create a measured total.

StrongSORT++ includes its full-sequence offline AFLink/GSI cost amortized over 6,630 or 7,200 frames, in addition to online tracking. Its value is marked `online_plus_amortized_offline`; it is not causal online latency. The old full-stage experiment remains in the archive rather than being relabeled as the current benchmark.

The [ablation](ablation.md) uses the same accuracy protocol and common final thresholds. Its unaffected baseline/B/C/BC times retain the existing factorial batch; A/AB/AC/ABC use no-damping repeat measurements. In particular, RoundaboutHD/CDFF ByteTrack is 5.14 ms in the main table and 4.36 ms in the factorial batch. The accuracy configuration is the same; the timing records are distinct.

## Detector and embedded measurements

See [compression](compression.md) for separate detector AP, dataset scopes and directly measured detector time. See [deployment](deployment.md) for Jetson backend and replay workloads. Tracker time, detector time, full processing time, display throughput and read-to-output latency describe different intervals. The coherent six-run Jetson replay summary remains 11.43 → 20.31 FPS; the mixed-batch manuscript transcription is archived separately.
