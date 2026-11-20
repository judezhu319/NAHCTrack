# Experimental results

[README](../README.md) · [Evaluation protocol](evaluation.md) · [CSV data](../results/README.md)

## Detector accuracy and efficiency

LAMP and DepGraph reduce CDFF-DETR from 12.3M to 8.9M parameters and from 55.1 to 39.7 GFLOPs. In Table 2, the detector weight size decreases from 23.9 to 17.4 MiB. Pruning increases desktop detection throughput from 38.96 to 45.86 fps on UA-DETRAC and from 36.68 to 42.28 fps on RoundaboutHD. AP changes from 85.40% to 85.72% and from 84.92% to 83.38%, respectively. The [detector comparison](../results/detector_comparison.csv) includes RT-DETR-R18 and both CDFF-DETR models.

## Main comparison

The [92-row CSV](../results/tracker_comparison.csv) reports 23 configurations under two vehicle datasets and two detector settings. Accuracy uses 3,204 UA-DETRAC frames and 3,600 RoundaboutHD frames, with fresh tracker state at each selected half. Values below are ByteTrack → NAHCTrack.

| Dataset | Detector | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ |
|:--|:--|--:|--:|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 76.25 → **83.02** | 76.81 → **83.27** | 84.61 → **92.06** | 91.62 → **95.24** | 5 → **2** |
| UA-DETRAC | Pruned CDFF-DETR | 78.45 → **84.67** | 79.50 → **85.31** | 86.89 → **92.86** | 93.52 → **96.45** | 1 → **0** |
| RoundaboutHD | CDFF-DETR | 68.80 → **77.79** | 67.37 → **77.00** | 74.00 → **81.53** | 79.32 → **84.63** | 58 → **38** |
| RoundaboutHD | Pruned CDFF-DETR | 68.06 → **76.87** | 67.57 → **76.54** | 70.65 → **79.51** | 77.69 → **82.94** | 50 → **37** |

Across the four settings, HOTA improves by 6.22–8.99 percentage points and IDF1 by 2.93–5.31 points. Total IDSW decreases from 114 to 77, a 32.46% reduction.

With pruned CDFF-DETR on UA-DETRAC, NAHCTrack has the highest HOTA, AssA and IDF1, with zero IDSW tied with BUSCA. On original-detector UA-DETRAC, it ranks third in those three accuracy metrics. Deep OC-SORT leads HOTA at 83.64, and ConfTrack leads IDF1 at 95.54.

On original-detector RoundaboutHD, NAHCTrack leads AssA and IDF1, and ranks second in HOTA behind TrackSSM's 78.62. MotionTrack has fewer switches, 32 versus 38. With the pruned detector, NAHCTrack ranks second in AssA, IDF1 and IDSW, and fourth in HOTA. C-TWiX reaches AssA 77.36 and IDF1 83.33, while MotionTrack has 30 switches.

NAHCTrack's tracker-only times are 13.14/13.22 ms on UA-DETRAC and 36.26/36.13 ms on RoundaboutHD, in original/pruned order. Across the four settings, NAHCTrack takes 6.23–8.71 times as long as ByteTrack and 73.1%–84.3% less time per frame than the fastest ReID-based tracker in each setting. The [evaluation protocol](evaluation.md) specifies the timing boundaries. The [reproduction guide](roundabout_reproduction.md) covers the ByteTrack and NAHCTrack accuracy rows with original RoundaboutHD CDFF-DETR.

## Component ablation

The [32-row experiment](../results/ablation.csv) evaluates all eight A/B/C combinations under four settings with shared detections, thresholds and lifecycle rules.

| Component | Change |
|:--|:--|
| A | CIAN process- and observation-noise adaptation |
| B | High-confidence dominance reassignment, fixed-area recovery and forecast-calibrated history recovery |
| C | Low-confidence screening with calibrated interval support |

| Dataset | Detector | A − baseline HOTA (pp) | A → AB IDSW | ABC − AB HOTA (pp) |
|:--|:--|--:|--:|--:|
| ua | cdff | +5.68 | 3 → 3 | +1.09 |
| ua | prune | +5.59 | 1 → 0 | +0.49 |
| roundhd | cdff | +5.48 | 54 → 43 | +2.04 |
| roundhd | prune | +5.55 | 47 → 37 | +2.10 |

CIAN alone adds 5.48–5.68 HOTA points for 0.08–0.71 ms/frame of extra tracking time. On RoundaboutHD, B alone removes 13 ID switches with either detector. Adding C to AB improves HOTA by 0.49–2.10 points across the four settings. B accounts for most of the additional work. Removing it from ABC saves 10.25–10.54 ms/frame on UA-DETRAC and 30.33–30.47 ms/frame on RoundaboutHD.

## Process and observation noise

The [16-row Q/R ablation](../results/qr_ablation.csv) keeps B/C enabled and varies process-noise and observation-noise adaptation.

| Dataset | Detector | Neutral HOTA | Q only | R only | Q+R |
|:--|:--|--:|--:|--:|--:|
| ua | cdff | 76.98 | 78.44 | 83.00 | 83.02 |
| ua | prune | 78.70 | 80.02 | 84.68 | 84.67 |
| roundhd | cdff | 71.41 | 72.72 | 77.77 | 77.79 |
| roundhd | prune | 70.48 | 71.86 | 76.85 | 76.87 |

Relative to neutral noise, adapting R alone adds 6.18 HOTA points on average, compared with 1.36 for Q alone. Adding Q to R changes HOTA by at most 0.02 points and removes one more ID switch on original-detector UA-DETRAC. In the [high-confidence control](../results/observation_control.csv), fixing R at its lower bound for high-confidence detections changes the four percentage-based metrics by less than 0.001 points and preserves each IDSW count.

## Parameter sensitivity

The [98-row export](../results/sensitivity.csv) contains 49 plotted values per dataset with pruned CDFF-DETR. Each sweep changes one parameter around the shared center.

| Parameter | Center | Evaluated values |
|:--|--:|:--|
| `track_thresh` | 0.65 | 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75 |
| `gamma` | 64 | 8, 16, 24, 32, 48, 64, 96 |
| `r_min` | 0.001 | 1/3000, 0.001, 0.003, 0.01, 0.03, 0.1 |
| `q_min` | 0.125 | 0.0625, 0.125, 0.25, 0.5, 1, 1.5, 2 |
| `match_thresh` | 0.8 | 0.6, 0.7, 0.75, 0.8, 0.85, 0.9 |
| `hist_cap` | 16 | 8, 16, 24, 32, 48 |
| `s_compete` | 0.3 | 0.2, 0.3, 0.4, 0.5, 0.6, 0.7 |
| `n_selfcheck` | 4 | 1, 2, 3, 4, 5 |

The center gives HOTA 84.6706 on UA-DETRAC and 76.8653 on RoundaboutHD. All swept results span HOTA 83.0096–84.9218 and 74.3107–77.1364 respectively. These measurements describe local sensitivity around the vehicle configuration. The CSV retains the paired IDSW counts for each point.

## Qualitative comparisons

The README shows the ByteTrack and NAHCTrack rows from Figs. 9–11. The figures use original CDFF-DETR on UA-DETRAC and the pruned detector on RoundaboutHD. Fig. 9 follows a vehicle through occlusion in MVI_40992 and another in cam03. NAHCTrack retains ID 6 and ID 29, respectively. ByteTrack briefly switches to ID 5 in the first scene and switches from ID 35 to ID 45 after a missed match in the second.

| Scene | ByteTrack matched/GT frames | NAHCTrack matched/GT frames | ByteTrack FN/GT | NAHCTrack FN/GT |
|:--|--:|--:|--:|--:|
| MVI_40772 | 100/116 | 105/116 | 531/9694 | 247/9694 |
| MVI_40131 | 216/231 | 218/231 | 362/7272 | 365/7272 |
| MVI_40992 | 108/121 | 121/121 | 189/2343 | 36/2343 |
| MVI_63553 | 42/51 | 51/51 | 372/4824 | 359/4824 |
| cam01 | 191/202 | 201/202 | 499/5752 | 450/5752 |
| cam02 | 180/186 | 185/186 | 236/4812 | 164/4812 |
| cam03 | 291/323 | 322/323 | 343/7638 | 147/7638 |
| cam04 | 201/221 | 221/221 | 314/7214 | 233/7214 |

Fig. 10 counts each matched frame once, including matches across predicted IDs. NAHCTrack covers more frames than ByteTrack for all eight selected vehicles and more than every other tracker shown for seven. Fig. 11 aggregates misses over each complete test segment. Relative to ByteTrack, total misses fall in seven scenes and increase by three in MVI_40131. Among all five trackers shown in the paper, NAHCTrack has the fewest scene-wide misses in six scenes and the fewest misses inside the marked regions in all eight. The maps use a 32 × 18 grid and a shared 0–100% FN/GT scale. Cells with fewer than five GT observations remain uncolored, and their observations still count toward the totals.

## Additional MOT20 evaluation

The latter halves of MOT20-01, 02, 03 and 05 contain 4,463 frames. The five local methods share YOLOX-X detections from the SparseTrack weights trained on CrowdHuman and the development halves. Their metrics use combined-sequence TrackEval aggregation. † enables ReID; § marks the FACT literature reference.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| ByteTrack | 68.04 | 64.83 | 87.70 | 82.99 | 1100 | 45.84 |
| SparseTrack | 69.90 | 67.77 | 87.84 | 85.32 | 990 | 18.14 |
| IMM-JHSE | 69.38 | 67.86 | 86.00 | 85.36 | 3016 | 461.56 |
| SRITrack † | 66.39 | 61.71 | 86.54 | 80.20 | 2799 | 856.60 |
| FACT † § | 70.10 | — | 86.90 | 86.20 | 1146 | — |
| NAHCTrack | 69.47 | 66.89 | 87.88 | 84.53 | 1056 | 1165.37 |

FACT values are quoted from [Song et al., *FACT: Feature Adaptive Continual-learning Tracker for multiple object tracking*](https://doi.org/10.1016/j.knosys.2026.115935), using its reported YOLOX-X configuration with FAC enabled. Its missing AssA and timing are not supplied or inferred. This reference does not share the local detection cache. The [CSV](../results/mot20_comparison.csv) identifies its source explicitly.

NAHCTrack uses development-calibrated `gamma=32`, `r_min=0.01`, `r_max=2`, `n_selfcheck=10`, `track_buffer=45`, `low_thresh=0.165`, `track_thresh=0.625` and `match_thresh=0.775`. Relative to the local ByteTrack run, HOTA, AssA, MOTA and IDF1 improve by 1.43, 2.06, 0.18 and 1.54 percentage points. IDSW decreases by 44, and tracker time increases from 45.84 to 1165.37 ms/frame.

## Jetson inference and video throughput

The [edge detector benchmark](../results/jetson_detector.csv) compares six inference configurations of the pruned detector on a Jetson Orin Nano Super. TensorRT FP16 processes a 640 × 640 input in 36.48 ms on UA-DETRAC and 46.45 ms on RoundaboutHD (27.41 and 21.53 detector fps). Relative to PyTorch FP32, energy per detected frame falls from 1.6750 to 0.4763 J on UA-DETRAC and from 1.2732 to 0.5005 J on RoundaboutHD.

The [scheduling experiment](../results/jetson_scheduling.csv) uses the same 180-frame, 1280 × 720 road video and pruned UA-DETRAC detector in TensorRT FP16 for both runs. Overlapping GPU inference with CPU postprocessing, tracking and drawing increases the sustained display rate from 11.25 to 21.34 fps (+89.7%). The mean display period falls from 88.89 to 46.85 ms, while mean latency from reading a frame to finishing its drawing increases from 87.39 to 98.36 ms.
