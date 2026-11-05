# Evaluation protocol

[README](../README.md) · [Results](results.md) · [Reproduction](reproducibility.md)

## Datasets

The experiments use the subsets below, not the complete datasets. The [RoundaboutHD reproduction package](roundabout_reproduction.md) supplies the evaluated frames and annotations from the [official dataset archive](https://doi.org/10.15125/BATH-01574), with its MIT license and attribution retained. Obtain UA-DETRAC data from the [project page](https://sites.google.com/view/daweidu/projects/ua-detrac); those data are not redistributed here.

| Dataset | Evaluated views | Frames | Native resolution | Source rate | Valid boxes | Identities |
|:--|:--|--:|:--|--:|--:|--:|
| UA-DETRAC | MVI_39851, MVI_40131, MVI_40992, MVI_63553 | 6,630 | 960 × 540 | 25 FPS | 30,258 | 299 |
| RoundaboutHD | cam01–cam04, 1,800 frames each | 7,200 | 3840 × 2160 | 15 FPS | 46,546 | 239 |

UA-DETRAC evaluates cars, including occluded and truncated boxes. Its 172 frames without listed targets are evaluated as empty frames; no parking polygons are applied. RoundaboutHD evaluates vehicles as one class, using original zero-based frames 7200–8999 per camera, renumbered locally. These eight views informed method development and parameter selection. Detector AP uses separate image sets and class scopes.

Detection directly resizes each image to 640 × 640, converts BGR to RGB and normalizes pixel values by 255. Predicted boxes are mapped back to original-image coordinates before tracking. The parking-region treatment below is an evaluation step, not image preprocessing or an online tracking operation.

## RoundaboutHD parking regions

The comparison, ablation and sensitivity studies use `roundhd_valid_gt_priority_frame_parking_ignore_v1`. Tracking receives the full detections and produces unfiltered trajectories. Before evaluation:

1. Keep every valid GT observation; 32 conflicting boxes in 16 frames of cam03/cam04 remain ignore regions.
2. Protect predictions assigned one-to-one to valid GT by Hungarian matching at IoU ≥ 0.5.
3. Ignore unprotected predictions whose centers lie inside or on a frozen parking polygon, or whose intersection with a conflicting-GT box exceeds half the prediction area.

The [protocol JSON](../results/parking_protocol.json) contains polygons in original-image coordinates. No track ID, minimum duration or displacement threshold selects predictions. HOTA, CLEAR and identity metrics use the same filtered arrays. This custom evaluation rule is separate from the online tracker.

## Metrics

| Metric | Aggregation |
|:--|:--|
| HOTA, DetA, AssA | Mean over IoU thresholds 0.05, 0.10, …, 0.95, then equal-weight mean over four views |
| MOTA, IDF1 | Equal-weight mean over four views, in percent; matching IoU 0.5 |
| IDSW, FP, FN | Sum over four views |
| Accuracy difference | Percentage points unless explicitly identified as relative percent |

HOTA takes the square root of detection accuracy × association accuracy at each threshold before averaging. It cannot be reconstructed from the averaged DetA and AssA. Macro-averaged MOTA and IDF1 likewise cannot be reconstructed from pooled counts.

## Tracker settings

For paper reproduction, the tracker parameter is `frame_rate=30` on UA-DETRAC and `frame_rate=15` on RoundaboutHD. The UA setting differs from the source video's 25 FPS and determines the lost-track buffer; retain the experiment setting when comparing with the reported results.

The manuscript compares 22 configurations: 12 without ReID and 10 with ReID. The included ByteTrack baseline uses the same 0.65 high-confidence split and lifecycle as NAHCTrack, with A/B/C disabled. Current NAHCTrack uses history capacity 16, four self-check samples, competitor support 0.3, observation exponent 64, process-noise minimum 0.125 and observation-noise minimum 0.001, without small-target damping. Other trackers retain their evaluated configurations.

ReID configurations use VeRi-776 FastReID SBS-R50-IBN features. TrackSSM uses the authors' MOT17 motion-network weights without ReID. SU-T uses the official SUT_UKF branch without ReID. SRITrack uses its online association and camera-motion compensation with the shared vehicle ReID model, without sports-domain PTA retraining. These comparison-model weights are not distributed here.

The completed TrackSSM/SU-T/SRITrack runs use the canonical detector inputs and common protocol. Retained SparseTrack, MotionTrack and ConfTrack results come from their recorded comparison runs; bitwise detector equivalence across every backend of all 22 configurations was not established.

## Hardware and timing

The workstation has an AMD Ryzen 7 6800H CPU, AMD Radeon RX 6800S GPU and 24 GB RAM, running Windows 11, Python 3.10.8 and ONNX Runtime 1.20.1. Detection uses DirectML FP32, 640 × 640 input and batch size one. Detector training used a separate RTX 4090 environment.

The main table reports **tracker-only ms/frame**: applicable online ReID inference, motion prediction, association, state/lifecycle update and construction of MOT output rows. It excludes detection, image reading, initialization, evaluation filtering, visualization and disk output. ReID includes crop preparation, network execution and feature normalization. StrongSORT++ additionally includes full-sequence AFLink/GSI time amortized over the dataset and is labeled `online_plus_amortized_offline`.

The NAHCTrack and new-three-method measurements use 30 initialization frames and 20 timed frames per view, repeated three times: 240 observations per dataset–detector setting. Accuracy uses all evaluated frames. The [NAHCTrack stage measurements](../results/nahctrack_stages.csv) give in-memory detection-plus-tracking times of 52.08/47.07 ms on UA-DETRAC and 74.92/70.84 ms on RoundaboutHD (original/pruned detector), excluding decoding and display.

In the ablation, A/AB/AC/ABC use the no-damping timing batch; baseline/B/C/BC retain the factorial timing batch. For example, RoundaboutHD/CDFF ByteTrack is 5.14 ms in the main comparison and 4.36 ms in the factorial table. These are distinct measurements of the same accuracy configuration. Independent detector timings must not be added to these tracker times to claim measured end-to-end throughput.
