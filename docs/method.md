# How CHART works

[README](../README.md) · [API](api.md) · [Ablation](ablation.md) · [Evaluation](evaluation.md)

CHART extends ByteTrack with two kinds of evidence already available in tracking: the quality of a current detection and the history of accepted boxes. CIAN adapts Kalman noise. HC-IoU uses historical overlap during association. The state representation, track lifecycle and posterior-box output remain shared with the included baseline. This note follows the v31 manuscript and the released implementation; the method is unchanged from revision 29.

## CIAN: adapt uncertainty before and after association

<img src="../assets/cian.png" alt="CIAN: cached innovation changes prediction uncertainty; confidence changes observation weight" width="100%">

The ellipses illustrate covariance, not an extra association gate. CIAN changes subsequent boxes through Kalman updates; increasing process noise does not immediately enlarge an IoU gate or move the current predicted box. The precise process multiplier uses the nested clipping in the equation below.

CIAN separates two signals in time:

1. **Before association**, the last accepted observation's normalized innovation controls the next prediction's process-noise multiplier.
2. **After a match**, the current detection confidence controls observation noise. A new innovation is computed using the baseline observation covariance and cached for a later prediction.

The state contains box center, aspect ratio, height and their velocities. Prediction retains ByteTrack's mean transition:

$$
x_t^-=Fx_{t-1}^+,\qquad
P_t^-=FP_{t-1}^+F^\top+q_tQ_{0,t}.
$$

Here `Q₀` and `R₀` are the baseline's height-dependent covariance matrices. For a matched detection, the normalized innovation is computed **before** the confidence-adaptive observation update:

$$
v_t=z_t-Hx_t^-,\qquad
\nu_t=\frac{1}{4}v_t^\top S_{0,t}^{-1}v_t,
\qquad S_{0,t}=H P_t^- H^\top+R_{0,t}.
$$

The process-noise multiplier for the next prediction is

$$
q_{t+1}=\operatorname{clip}\!\left(
\lambda_s(h)\operatorname{clip}(\sqrt{\nu_t},0.5,10),0.5,10\right),
$$

where the small-box factor is `0.7` for height below 64 pixels and `1` otherwise. The implementation reads height from the state **before prediction**. A larger multiplier increases prediction covariance for the same incoming state. The association costs still use box overlap; there is no additional Mahalanobis association gate.

The confidence-dependent observation multiplier is

$$
r_t=\operatorname{clip}\!\left(
\left(\frac{1+0.5}{1+c_t}\right)^{1.5},0.5,4\right),
\qquad R_t=r_tR_{0,t}.
$$

The Kalman gain and posterior mean are

$$
K_t=P_t^-H^\top(HP_t^-H^\top+r_tR_{0,t})^{-1},
\qquad x_t^+=x_t^-+K_tv_t.
$$

A weak detection therefore receives less weight in the state update. Computing the cached innovation with neutral `R₀` keeps the confidence multiplier from also changing the signal used to scale the next process covariance. Ordinary matches and reactivated tracks use the same rule. New tracks start with `ν = 1`; unmatched tracks keep their last valid innovation. No future observation is used in a current prediction.

For example, in one dimension, take a predicted center of `100`, an observation of `110`, and `P⁻ = R₀ = 4`. At confidence `0.2`, `r ≈ 1.40` gives a posterior center of `104.17`; at confidence `0.9`, `r ≈ 0.70` gives `105.88`. The more confident observation pulls the estimate farther toward the observed center. This is an illustrative calculation, not a measured tracking result.

With cached `ν = 1`, current confidence `0.5` and pre-prediction height at least 64 pixels, both multipliers equal one: the filter step reduces to the baseline step for the same incoming state. Below 64 pixels, the `0.7` small-box damping remains active. This neutral condition concerns the filter, not the separate HC-IoU association changes.

## HC-IoU: compare a candidate with the observed history

<img src="../assets/history.png" alt="Motion-compensated history, point support for high scores and interval support for low scores" width="100%">

Each track retains up to **24 accepted high-score boxes**. Boxes whose confidence reaches the history median are selected. At least four stored boxes and three selected boxes are needed; shorter histories retain ordinary IoU.

A confidence-squared weighted line fits box centers and log width/height over time. The current candidate is moved back to the stored times using this motion; each size multiplier is limited to `[0.5, 2]`. The resulting overlaps provide:

| Symbol | Evidence |
|:--|:--|
| `u` | Current IoU between prediction and detection |
| `T` | Confidence-weighted pooled intersection divided by pooled union |
| `[L, U]` | Minimum and maximum historical overlap |
| `ρ` | Reliability from history length, fit error and the gap length |
| `κ` | Self-overlap reference from causal held-out history fits |

Self-overlap calibration uses causal held-out fits: each of the last three eligible observations is predicted using only its predecessors. The low-score stage uses the median self-overlap; lost-track recovery uses a forecast from its robust log trend. The reference defaults to one when no valid sample is available.

### One kernel, two support shapes

For interval width `β`, correction strength `λ` and reference `κ`, define

$$
s^{\mathrm{lo}}=\operatorname{clip}\left(\frac{(1-\beta)T+\beta L}{\kappa},0,1\right),
\qquad
s^{\mathrm{hi}}=\operatorname{clip}\left(\frac{(1-\beta)T+\beta U}{\kappa},0,1\right).
$$

Project the current IoU onto this support, then control upward correction with gate `g`:

$$
p=\min(s^{\mathrm{hi}},\max(s^{\mathrm{lo}},u)),\qquad
\tilde p=\begin{cases}p,&g=1,\\\min(u,p),&g=0,\end{cases}
\qquad J=(1-\lambda)u+\lambda\tilde p.
$$

Downward corrections remain possible when the upward gate is closed. A negligible calibration reference gives neutral support `[0, 1]` in the implementation.

| Use | Width `β` | Strength `λ` | Reference `κ` | Upward gate `g` |
|:--|--:|:--|:--|:--|
| High-score dominance reassignment | 0 | Reliability `ρ` | 1 | Open within admissible reassignment edges |
| Residual lost-track HC-IoU recovery | 0 | Reliability `ρ` | Forecast self-overlap | Open within the residual recovery graph |
| Low-score screening | 1 | 1 | Median self-overlap | Current IoU ≥ 0.5 and calibrated support dominance |

At `β = 0`, support collapses to a point. At `β = 1`, it spans the calibrated historical overlap range. The surrounding policies determine which assignments the kernel may change.

### High-score stage: identity recovery

For detection confidence above `0.45`, CHART begins with ByteTrack's score-weighted assignment and cost gate `0.8`.

History then refines admissible active-track assignments. A challenger must dominate the incumbent's historical overlap interval and satisfy the original cost and temporal-overlap gates. These edges are reassigned with reliability-weighted point support:

$$
J^{(H)}=(1-\rho)u+\rho\operatorname{clip}(T/\kappa,0,1).
$$

The dominance step uses `κ = 1`. Residual lost tracks receive two additional recovery passes: a fixed-area overlap bound, then forecast-calibrated HC-IoU. Earlier matches are protected. The fixed-area bound is a separate geometric recovery score; it is not the interval used by the low-score stage.

### Low-score stage: weak-observation screening

Only active tracks left unmatched are considered with detections satisfying `0.1 < confidence < 0.45`. The support interval is `[L/κ, U/κ]`, clipped to `[0, 1]`, with the median self-overlap reference.

An IoU inside the support interval is kept. An IoU above it is capped. An IoU below it is raised only when

$$
u_{ij}\geq0.5\quad\text{and}\quad
s^{\mathrm{lo}}_{ij}>\max_{k\ne i}s^{\mathrm{hi}}_{kj}.
$$

The dominance comparison uses **calibrated, clipped** bounds, with each competing track's own reference. It is not a comparison of raw `L` against raw `U`; the high-score reassignment policy uses a different historical-dominance test. Assignment uses the corrected similarity and ByteTrack's cost gate `0.5`.

This stage screens ambiguous weak boxes without allowing unsupported upward corrections. Histories are extended **after** both association stages and filter updates, so the current detection does not supply its own historical evidence.

## One frame, in order

```text
Detections in original-image coordinates
  → separate high-score and low-score detections
  → predict active and lost tracks with cached-innovation CIAN
  → primary high-score assignment
  → history-supported dominance reassignment and lost-track recovery
  → low-score interval screening for unmatched active tracks
  → confidence-adaptive updates, confirmation and reactivation
  → initialize, expire and deduplicate using the shared lifecycle
  → append accepted high-score history
  → return confirmed active posterior boxes and IDs
```

Detection, detector pruning and deployment scheduling are outside the public tracker's `update` call. The tracker accepts any detector's compatible boxes; the paper's CDFF-DETR checkpoints are not part of the release.

## Reading the implementation

| Location | Responsibility |
|:--|:--|
| [`src/chart/`](../src/chart/) | Public `CHART` / `ByteTrack` interface and CLI |
| [`src/chart/_vendor/amem/noise.py`](../src/chart/_vendor/amem/noise.py) | CIAN noise scaling |
| [`src/chart/_vendor/unified_iou.py`](../src/chart/_vendor/unified_iou.py) | Historical overlap evidence and its calibrated similarity |
| [`src/chart/_vendor/stagewise_tracker.py`](../src/chart/_vendor/stagewise_tracker.py) | Stage order and high-/low-score association policies |

The internal `amem` directory name is retained from the implementation lineage. The CHART method documented here is **CIAN plus HC-IoU**; it does not use the earlier STE extrapolation or GCD association variant.
