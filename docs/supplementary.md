# Supplementary experiments

[README](../README.md) · [Main comparison](results.md) · [Component ablation](ablation.md) · [Measurement protocol](evaluation.md)

The 29 October 2026 update adds four experiments with distinct questions: how parking-area evaluation affects the scores, how the original working point responds to parameter changes, how noise schemes compare with association fixed, and where the complete pipeline spends its time. The original defaults and full-frame main tables are retained.

## E1: parking-area evaluation

**Question:** How much of RoundaboutHD's false-positive burden depends on whether stationary parking-area tracks are evaluated?

The experiment filters existing ground-truth and predicted trajectories independently using fixed polygons. A trajectory is removed only if it has at least 15 observations, all observed box centers lie inside the same polygon, and the diagonal of its center-coordinate envelope is at most 40 pixels in the original 3840 × 2160 image. No prediction-to-ground-truth match is used to select tracks. There is no detector or tracker rerun. The [protocol and polygons](../results/parking_protocol.json) specify this custom sensitivity analysis; it is not a full reproduction of the dataset's official evaluation.

All 16 methods, two detectors and four views are evaluated: 128 sequence results and 32 aggregated configurations. The [original](../results/parking_original.csv) and [filtered](../results/parking_filtered.csv) tables retain every method, not just the examples below.

| Method | Detector | HOTA, original → filtered | MOTA, original → filtered | IDF1, original → filtered | FP, original → filtered | IDSW, original → filtered |
|:--|:--|--:|--:|--:|--:|--:|
| ByteTrack | CDFF-DETR | 45.06 → 61.91 | -95.15 → 50.62 | 45.69 → 70.13 | 87608 → 20593 | 109 → 109 |
| NAHCTrack | CDFF-DETR | 47.72 → 65.17 | -88.13 → 53.27 | 48.50 → 73.70 | 84910 → 20022 | 73 → 73 |
| ByteTrack | Pruned | 44.76 → 60.81 | -103.18 → 44.69 | 45.01 → 68.37 | 91235 → 23318 | 110 → 110 |
| NAHCTrack | Pruned | 47.54 → 65.81 | -93.52 → 55.31 | 48.14 → 74.51 | 87428 → 19046 | 71 → 71 |

All 32 configurations have positive MOTA after filtering. NAHCTrack retains the fewest ID switches under both detectors; its HOTA rank changes from 6 to 8 with CDFF-DETR and stays at 7 with the pruned detector. No ground-truth trajectory is removed. CLEAR TP/FN/IDSW and Identity TP at IoU 0.5 are unchanged for all 128 sequence results. Across the 2,432 HOTA threshold/sequence cells, TP changes in 80 cells, ranging from −8 to +1. Thus this is a change in evaluation scope with small threshold-dependent matching effects, not an equivalent increase in tracker capability.

## E2: parameter sensitivity

**Question:** Does the original NAHCTrack working point depend on a narrow parameter choice?

Each sweep changes one parameter with pruned CDFF-DETR detections fixed. The six grids contain 35 values per dataset; their six occurrences of the default reuse the same complete run. There are 30 unique configurations per dataset and [70 reported rows](../results/sensitivity.csv). All accuracy runs use the full original evaluation range, without E1 filtering.

| Parameter | Default | Values | Meaning |
|:--|--:|:--|:--|
| `q_max` | 10 | 2, 4, 6, 8, 10, 15, 20 | Upper process-noise scale bound |
| `h_small` | 64 px | 0, 32, 48, 64, 96, 128 | Small-box damping threshold; zero disables the branch |
| `gamma` | 1.5 | 0, 0.5, 1, 1.5, 2, 3 | Observation-noise exponent |
| `hist_cap` | 24 | 8, 12, 16, 24, 32, 48 | Accepted high-score history capacity |
| `s_compete` | 0.5 | 0.3, 0.4, 0.5, 0.6, 0.7 | High-score reassignment eligibility threshold |
| `n_selfcheck` | 3 | 1, 2, 3, 4, 5 | Recent self-check samples for median/trend calibration |

The `q_max` sweep retains the small-box factor of 0.7 and the lower bound of 0.5. The observation multiplier is `clip((1.5/(1+c))**gamma, 0.5, 4)`; gamma zero makes it neutral. Changing `s_compete` does not change the low-score IoU gate. Fewer than three valid self-check samples still do not fit a trend.

| Parameter | UA HOTA range | RoundaboutHD HOTA range |
|:--|--:|--:|
| q_max | 78.06–78.72 | 47.20–47.56 |
| h_small | 78.47–78.79 | 47.36–47.62 |
| gamma | 77.95–79.28 | 47.05–47.88 |
| hist_cap | 78.09–78.83 | 47.24–47.72 |
| s_compete | 78.70–78.70 | 47.54–47.59 |
| n_selfcheck | 78.64–78.74 | 47.50–47.54 |

For `q_max` from 8 to 20, HOTA varies by at most 0.04 points on either dataset. Increasing gamma from 0 to 3 raises HOTA by 1.33 points on UA-DETRAC and 0.83 on RoundaboutHD; the original gamma 1.5 is not the best score in this sweep. History capacity 24 gives the fewest RoundaboutHD switches in its grid (71), while capacity 16 gives higher HOTA/IDF1 (47.72/48.53 versus 47.54/48.14) with 73 switches. The main result keeps the original defaults, rather than selecting them again using this sweep.

Timing uses 960 frames per configuration in three serial repeats. The second repeat was slower and is retained: the default is 13.50 ± 7.35 ms on UA and 39.81 ± 11.56 ms on RoundaboutHD. Differences of approximately 1–3 ms between parameter means do not establish stable acceleration in this batch. The CSV includes every mean and repeat SD. E3 uses an independent timing batch, so its default timing is not a direct speed comparison with E2.

## E3: noise replacement with fixed association

**Question:** Which benefits come from CIAN's particular noise signal when the high/low-score HC-IoU association and lifecycle remain fixed?

All five schemes use the pruned detector and the original full-frame evaluation. They change Q/R scaling only. Coefficients multiply covariance matrices directly.

| Scheme | Process covariance | Observation covariance |
|:--|:--|:--|
| KF | `Q0` | `R0` |
| NSA-KF | `Q0` | `(1-c) R0` |
| DANKF-style | `sigmoid(30(Cprev-0.1)) Q0` | `sigmoid(30(0.4-c)) R0` |
| CIAN-cost | Last matched geometric IoU cost mapped to CIAN's Q range | Same as CIAN |
| CIAN | Last accepted normalized innovation, with small-box damping | `clip((1.5/(1+c))**1.5, 0.5, 4) R0` |

NSA-KF uses the covariance formula in [GIAOTracker, Eq. (2)](https://openaccess.thecvf.com/content/ICCV2021W/VisDrone/papers/Du_GIAOTracker_A_Comprehensive_Framework_for_MCMOT_With_Global_Information_and_ICCVW_2021_paper.pdf) and [StrongSORT, Eq. (9)](https://arxiv.org/pdf/2202.13514). This differs from multiplying the observation standard deviation by `(1-c)` and then squaring it; the latter is the convention in the StrongSORT reference code.

DANKF-style transfers only the noise equations from *Robust panoramic multi-object tracking with category-aware data association and adaptive noise estimation for unmanned surface vehicles* ([DOI: 10.1016/j.eswa.2026.132283](https://doi.org/10.1016/j.eswa.2026.132283), Eqs. 13, 15 and 17), with lambda 30, beta 0.9 and sigma 0.4. For the controlled transfer, `Cprev` is ordinary `1-IoU` of the last successfully assigned prediction/detection before state update. It does not use the confidence-fused or HC-IoU score. It omits the original method's category-aware association and third-stage Gaussian cost, and applies neither CIAN's small-box damping nor its 0.5 lower bound. Before a first valid cost it uses `Q0`; a missed match retains the latest successful cost. These lifecycle conventions belong to this controlled transfer, not a complete USVTrack360 reproduction.

CIAN-cost uses the same geometric cost `d=clip(1-IoU,0,1)` before an accepted update. It caches `q_raw=0.5+9.5d` for the next prediction. If the pre-prediction box height is below 64 pixels, the coefficient becomes `max(0.5,0.7*q_raw)`; otherwise it stays `q_raw`. It retains CIAN's neutral initialization, observation-noise rule and last valid value when no new match arrives.

The [complete ten-row result](../results/noise_ablation.csv) is:

| Dataset | Noise scheme | HOTA ↑ | IDF1 ↑ | IDSW ↓ | Tracker ms/frame, mean ± repeat SD |
|:--|:--|--:|--:|--:|--:|
| UA-DETRAC | KF | 76.31 | 91.99 | 0 | 8.99 ± 0.41 |
| UA-DETRAC | NSA-KF | 81.28 | 95.30 | 0 | 9.18 ± 0.44 |
| UA-DETRAC | DANKF-style | 82.58 | 95.68 | 0 | 9.74 ± 0.65 |
| UA-DETRAC | CIAN-cost | 79.70 | 94.92 | 0 | 9.75 ± 0.47 |
| UA-DETRAC | CIAN | 78.70 | 94.19 | 0 | 9.81 ± 0.38 |
| RoundaboutHD | KF | 46.25 | 47.40 | 78 | 32.94 ± 1.15 |
| RoundaboutHD | NSA-KF | 49.27 | 48.22 | 73 | 33.01 ± 0.73 |
| RoundaboutHD | DANKF-style | 49.81 | 48.17 | 81 | 34.81 ± 1.41 |
| RoundaboutHD | CIAN-cost | 48.04 | 48.12 | 72 | 36.36 ± 2.02 |
| RoundaboutHD | CIAN | 47.54 | 48.14 | 71 | 35.37 ± 0.74 |

CIAN improves HOTA over fixed KF by 2.39/1.29 points on UA/RoundaboutHD and improves IDF1 on both. It gives the fewest RoundaboutHD switches among the five schemes (71 versus KF's 78). NSA-KF and DANKF-style achieve higher HOTA on both datasets; all five have zero switches on UA. CIAN therefore supports the measured identity-continuity benefit, without being the best noise scheme on every metric. Its added tracker time relative to KF is 0.826 ms on UA and 2.428 ms on RoundaboutHD in this batch.

E3 times 960 frames per scheme/dataset, giving 9,600 timed frames in three repeats. Its mean and repeat SD are from a dedicated serial run, not the parallel full-sequence accuracy run. The main A/B/C factorial timings and E2 timings are separate batches.

## E4: detection and tracking cost

**Question:** How much time is spent in detection, tracking and other timed intervals?

The [64-row stage table](../results/timing_stages.csv) provides direct measurements for every compared configuration, including FastTracker and TrackTrack. Sixty online configurations have three repeats; four StrongSORT++ configurations use one full-sequence run with offline AFLink/GSI amortized over all frames. Empty repeat-SD cells for these four rows mean no independent repeats, not zero variance.

The online total includes detection, ReID when used, tracker update, result formatting and timer gaps. It excludes decoding, loading, visualization and disk writes. StrongSORT++ offline processing includes its necessary result-file I/O. The [evaluation note](evaluation.md#workstation-and-full-pipeline-timing) gives exact windows, hardware, repeats, thread settings and boundaries.

For UA with CDFF-DETR, the 18.10 ms total difference between NAHCTrack and ByteTrack comprises 8.12 ms in detection, 9.97 ms in tracking and about 0.006 ms in the timer gap. Measuring the stages avoids attributing the entire pipeline difference to the new tracking mechanism. Neither the measured detection difference nor cross-batch time differences establish a particular power, temperature or frequency cause; those continuous hardware traces were not recorded.
