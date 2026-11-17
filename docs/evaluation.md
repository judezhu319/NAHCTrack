# Evaluation protocol

[README](../README.md) · [Results](results.md) · [Reproduction](reproducibility.md)

## Datasets and frame ranges

Vehicle tracking accuracy uses one selected half from each scene. Every tracker starts empty at the selected half's first frame. State from earlier frames is discarded.

| Dataset | Native resolution | Source rate | Evaluated frames | Valid GT observations | Identities |
|:--|:--|--:|--:|--:|--:|
| UA-DETRAC | 960 × 540 | 25 FPS | 3,204 | 24,133 | 199 |
| RoundaboutHD | 3840 × 2160 | 15 FPS | 3,600 | 25,416 | 133 |

| Dataset | Scene | Source-video interval | Frames |
|:--|:--|:--|--:|
| UA-DETRAC | MVI_40772 | 601–1200, one-based | 600 |
| UA-DETRAC | MVI_40131 | 1–822, one-based | 822 |
| UA-DETRAC | MVI_40992 | 1–1080, one-based | 1,080 |
| UA-DETRAC | MVI_63553 | 1–702, one-based | 702 |
| RoundaboutHD | cam01–cam04, each | 8100–8999, zero-based | 900 |

UA-DETRAC evaluates cars, including occluded and truncated boxes. Frames without listed targets are evaluated as empty frames. RoundaboutHD combines all four vehicle classes into one evaluation class. The methods use fixed, already trained original and pruned CDFF-DETR detectors. Detector AP is measured on separate image sets with its own class scope.

Obtain UA-DETRAC from its [project page](https://sites.google.com/view/daweidu/projects/ua-detrac). The [RoundaboutHD release bundle](roundabout_reproduction.md) retains 1,800 frames per camera, corresponding to zero-based source frames 7200–8999. The current script selects bundle frames 901–1800, corresponding to source frames 8100–8999, then rebases GT and output to 1–900. The paper's qualitative labels retain the bundle frame numbers. Data sources and terms are linked in the reproduction guide.

Detector preprocessing stretches the image to 640 × 640, converts BGR to RGB and normalizes pixel values by 255. Predicted boxes are mapped back to original-image coordinates. Tracking receives complete detector inputs and produces unfiltered trajectories.

## RoundaboutHD parking regions

Comparison, ablation and sensitivity use `roundhd_valid_gt_priority_frame_parking_ignore_v1`. Before evaluation, the common preprocessing applies the following steps.

1. Retain valid GT observations and treat conflicting same-frame annotations as ignore regions.
2. Protect predictions assigned one-to-one to valid GT by Hungarian matching at IoU ≥ 0.5.
3. Ignore unprotected predictions whose centers lie inside or on a frozen parking polygon, or whose overlap with a conflicting GT box exceeds half the prediction area.

The [protocol JSON](../results/parking_protocol.json) contains polygons in original-image coordinates. Track IDs, minimum durations and displacement thresholds do not select predictions. HOTA, CLEAR and identity metrics receive the same filtered arrays. The parking rules apply during evaluation, with the images and online tracker inputs retained in full.

## Metrics

| Metric | Vehicle-dataset aggregation |
|:--|:--|
| HOTA, DetA, AssA | Mean over IoU thresholds 0.05, 0.10, …, 0.95 within each scene, then equal-weight mean over four scenes |
| MOTA, IDF1 | Equal-weight mean over four scenes, in percent, with matching IoU 0.5 |
| IDSW, FP, FN | Sum over four scenes |
| Accuracy difference | Percentage points |

HOTA takes the square root of detection accuracy × association accuracy at each threshold before averaging. Preserve the per-scene computation when reproducing macro-averaged HOTA, MOTA and IDF1.

The additional MOT20 comparison uses the latter halves of MOT20-01, 02, 03 and 05, totaling 4,463 frames. Five local methods use the same YOLOX-X detections from the SparseTrack release, with combined-sequence TrackEval aggregation. The sixth row, FACT, is quoted from its paper's YOLOX-X + FAC configuration and is a literature reference rather than a run on these shared local inputs. Its unavailable AssA and time remain unreported. The November 17 manuscript reports SBS-S50 appearance features trained on the development halves for the pedestrian SRITrack configuration. NAHCTrack also uses parameters calibrated on the development halves. See the [results guide](results.md) for the values and FACT reference.

## Tracker configurations

The main comparison contains 23 configurations, consisting of 22 baselines and NAHCTrack. Thirteen baselines and NAHCTrack run without ReID, and nine baselines enable it. The [main CSV](../results/tracker_comparison.csv) records the names, publication venues, architectures and grouping. CATrack is reproduced from the paper using its MOT20 configuration. BUSCA uses ByteTrack as its base tracker. SUSHI uses vehicle-fine-tuned weights and offline hierarchical graph association in 320-frame chunks.

StrongSORT, Deep OC-SORT, ConfTrack, DiffMOT, TrackTrack, SRITrack and CATrack use SBS-R50-IBN vehicle appearance weights based on FastReID. BUSCA uses its accompanying ResNet50 encoder. Other learned methods retain their accompanying models. Comparison-model weights are obtained from their respective implementations.

The included ByteTrack baseline uses the same detections, 0.65 high-confidence split and lifecycle as NAHCTrack, with A/B/C disabled. NAHCTrack uses history capacity 16, four self-check samples, competitor support 0.3, observation exponent 64, process-noise minimum 0.125 and observation-noise minimum 0.001. Small-target damping is disabled.

For vehicle reproduction, use `frame_rate=30` on UA-DETRAC and `frame_rate=15` on RoundaboutHD. These tracker parameters control lost-track retention, giving 25 and 12 frames respectively. UA-DETRAC's source-video rate is 25 FPS. Unconfirmed matching uses a 0.7 cost gate. Track duplication is resolved at IoU > 0.85 by retaining the longer-lived trajectory.

## Hardware and timing

Vehicle tracking and timing use Windows 11 on an AMD Ryzen 7 6800H CPU, AMD Radeon RX 6800S GPU and 24 GB RAM. Numerical libraries and tracker workers use one CPU thread. Networks use DirectML where supported and CPU inference otherwise. Detection uses ONNX FP32, 640 × 640 input and batch size one. Detector training, pruning and fine-tuning use an RTX 4090 environment.

Main-table tracking time includes applicable appearance extraction, motion inference, association, state/lifecycle updates and MOT output formatting. It excludes detector inference, model initialization, warm-up, evaluation and file I/O. SUSHI reports complete-sequence offline processing amortized per frame.

Vehicle times retain completed measurements of the same configurations and are weighted by the actual frame counts of their original measurement segments. The accuracy figures use the selected halves listed above. The two frame scopes are recorded separately in the manuscript. The reproduction script checks tracking accuracy, and its wall-clock progress includes evaluation and I/O overhead. End-to-end detector-plus-tracker throughput requires a separately measured processing loop.

The retained ByteTrack, SparseTrack, IMM-JHSE and NAHCTrack MOT20 timings use 30 warm-up frames and 20 measured frames per scene, repeated three times, with equal scene averaging. SRITrack's updated time is the value reported in the November 17 manuscript for its new appearance configuration; the earlier SRITrack timing is superseded. FACT has no reported timing. Complete test halves determine local accuracy results.
