# How NAHCTrack works

[README](../README.md) · [API](api.md) · [Ablation](ablation.md) · [Supplementary experiments](supplementary.md)

NAHCTrack means **Noise-Adaptive and History-Calibrated Tracking**. CIAN adapts Kalman covariance; HC-IoU checks candidate detections against accepted box histories. The state, lifecycle and posterior-box output remain shared with the included ByteTrack baseline. The October 29 manuscript clarifies the equations and adds experiments; the tracking defaults are unchanged from the earlier CHART release.

## CIAN: separate motion consistency and detection confidence

<img src="../assets/cian.png" alt="CIAN innovation and confidence mappings, state-update example and causal order" width="100%">

The mean prediction retains the constant-velocity model. Covariance adapts as

$$
x_t^-=Fx_{t-1}^+,\qquad P_t^-=FP_{t-1}^+F^\top+q_tQ_{0,t}.
$$

After a successful match, compute the innovation with the baseline observation covariance:

$$
v_t=z_t-Hx_t^-,\qquad S_{0,t}=HP_t^-H^\top+R_{0,t},\qquad
e_t=\sqrt{\frac14\sum_{m=1}^{4}\frac{v_{t,m}^2}{(S_{0,t})_{mm}}}.
$$

The four observed components are center x/y, aspect ratio and height. Standardization accounts for their different scales. The implementation stores the squared quantity as `nu`: its Mahalanobis form is equivalent here because the baseline filter keeps different observed components uncoupled. The cached innovation uses neutral `R₀`, before applying the current confidence multiplier.

For the next prediction, the manuscript writes the default rule as

$$
q_{t+1}=\begin{cases}
\min(10,\max(0.5,e_t)),& h\ge64,\\
\min(7,\max(0.5,0.7e_t)),& h<64.
\end{cases}
$$

Height `h` is read from the state before that prediction. This is equivalent to the implementation's nested clipping and small-box factor. New tracks start with `nu = 1`; unmatched tracks retain their last accepted innovation. Changing process noise changes covariance and the later correction gain, not the current predicted mean or an additional IoU gate.

The current matched detection confidence sets

$$
r_t=\operatorname{clip}\left[\left(\frac{1.5}{1+c_t}\right)^{1.5},0.5,4\right],\qquad R_t=r_tR_{0,t}.
$$

With the default exponent and confidence in `[0,1]`, clipping is inactive. At confidence 0.2, 0.5 and 0.9, the multipliers are approximately 1.40, 1 and 0.70. Lower-confidence observations therefore have less influence on the posterior. Ordinary matches and reactivation use the same update order: compute/cache the neutral innovation, then apply the confidence-adaptive observation update.

## HC-IoU: motion-aligned historical overlap

<img src="../assets/history.png" alt="Motion compensation, overlap reliability and stage-specific historical support" width="100%">

Each track stores at most **24 accepted high-confidence boxes**. Select boxes whose confidence reaches the stored-history median. At least four stored and three selected observations are required. Fit a line to center x/y and log width/height, using squared confidence as the weight. Move the current candidate backward to each historical time using the fitted rates; clip each width/height multiplier to `[0.5,2]`.

Let `Iₖ` and `Aₖ` be the intersection and union areas between the historical box and the backward-projected candidate. The pooled support is

$$
s_k=I_k/A_k,\qquad s=\frac{\sum_k c_k^2 I_k}{\sum_k c_k^2 A_k},\qquad
s_{\min}=\min_k s_k,\quad s_{\max}=\max_k s_k.
$$

The historical reliability is

$$
\rho=\frac{n-2}{n-1}\frac{1}{1+\varepsilon}
\min\left(1,\frac{T}{\max(g,1)}\right),\qquad
\varepsilon=\sqrt{\frac{\sum_k c_k^2\sum_m\delta_{k,m}^2}{\sum_k c_k^2}}.
$$

Here `T` spans the first and last selected observations, and `g` is the gap from the latest selected observation to the current frame. Center residuals `δ` are normalized by the median selected width/height; log-size residuals keep their values. The factors account for sample count, fit consistency and stale history. Insufficient history gives `ρ = 0`.

### Causal self-check and reference score

Treat up to three stored high-confidence observations as held-out candidates, fitting each only from its preceding observations. Skip observations with insufficient preceding history. This reuses motion fitting and support calculation without recursively invoking self-check.

The reference `s₀` depends on the task:

| Use | Reference |
|:--|:--|
| Active-track reassignment | `1`; compare raw historical support |
| Low-confidence association | Median valid self-check score |
| Second lost-track recovery pass | Robust log-trend forecast of valid self-check scores |

The trend uses pairwise log-score slopes when at least three valid, positive scores are available. Otherwise it falls back to a bounded median; no valid score gives one. The internal names `T`, `L`, `U` and `kappa` in the original code correspond to the paper's pooled score `s`, raw extrema `s_min/s_max` and reference `s₀`; the paper uses `L/U` for the calibrated bounds below.

## High-confidence association

Detections with confidence above `0.45` enter four ordered steps.

1. **Initial assignment.** Match active and lost tracks with ByteTrack's cost `1 − cⱼuᵢⱼ` and gate `0.8`.
2. **Active-track reassignment.** A challenger can compete for a detection assigned to an active incumbent only if its raw minimum historical support exceeds the incumbent's raw maximum, its **original** cost is at most `0.8`, and its pooled support is at least `0.5`. Reassign admissible edges with the score below using `s₀ = 1`. Initially matched lost tracks are protected.
3. **First lost-track recovery.** For residual lost tracks and unmatched high-confidence detections, construct a historical reference box and use the fixed-area geometric score described below. Match with cost `1 − cⱼJ_A` and gate `0.8`.
4. **Second lost-track recovery.** Match remaining pairs with forecast-calibrated historical support and the same high-confidence cost gate. Restore the original identity for successful reactivations.

Reassignment and the second recovery pass use

$$
J^{(H)}=(1-\rho)u+\rho\min(1,s/s_0).
$$

The reliability is a fusion weight, not an extra numerical admission threshold. An active track that loses its assignment may continue in the low-confidence stage.

### Fixed-area reference-box recovery

The first recovery pass uses at most eight recent accepted high-confidence boxes. Compute componentwise median center velocity and median Euclidean velocity deviation. Keep the last observed size and extrapolate its center for the smaller of the current gap and observed history span. Blend that box with the Kalman prediction using a weight from observation count, velocity consistency and the gap. With fewer than three observations, use the Kalman box alone.

Write the predicted box as `b̂` and blended reference as `b̄`. Let `K = b̂ ∩ b̄` and `E = b̂ ∪ b̄`. A scoring region must contain `K`, remain inside `E`, and have the same area as `b̂`. The largest possible overlap score with detection `d` is

$$
J_A=\frac{I^*}{|\hat b|+|d|-I^*},\qquad
I^*=\min\left(|d\cap E|,\ |\hat b|-|K|+|d\cap K|\right).
$$

Three rectangle intersections suffice to evaluate this score. It permits a lagging prediction to recover a nearby detection without increasing the scoring region's area. It is separate from low-confidence interval calibration.

## Low-confidence association

Only still-unmatched confirmed active tracks enter this stage, with detections satisfying `0.1 < c < 0.45`. Calibrate the raw extrema using the median self-check reference:

$$
L=\min(1,s_{\min}/s_0),\qquad U=\min(1,s_{\max}/s_0).
$$

An IoU above `U` is capped. An IoU below `L` is raised only if `u ≥ 0.5` and this track's `L` exceeds every competitor's calibrated `U` for the same detection; otherwise keep `u`. Match with cost `1 − J⁽ᴸ⁾` and gate `0.5`. These bounds use each competing track's own reference, unlike the **raw** dominance comparison in active reassignment.

Insufficient history gives `[L,U] = [0,1]`. Such a track retains ordinary IoU and, when competing with another track, blocks an unsupported upward correction. Pairs whose current IoU is below 0.5 cannot gain acceptance through this rule. Remaining unmatched active tracks become lost; remaining low-confidence detections are discarded.

## Complete sequence workflow

```text
Initialize empty tracker and output trajectory collection
For every input image, in frame order:
  run the chosen detector; map boxes to original-image coordinates
  retain detection confidence and select the target classes
  predict active and lost tracks with cached-innovation CIAN
  split high-confidence and low-confidence detections
  run the four high-confidence assignment/recovery steps
  screen low-confidence matches for residual active tracks
  update matched states and reactivate recovered identities
  match unconfirmed tracks; initialize, expire and deduplicate tracks
  append accepted high-confidence observations to history
  return confirmed active posterior boxes and identity labels
Finish the sequence; reset before the next independent video
```

Detector inference and rendering belong to the calling application; `NAHCTrack.update` starts from detections. Updating histories after association prevents the current detection from supplying its own historical evidence.

## Code map and experiments

| Location | Responsibility |
|:--|:--|
| [`src/nahctrack/`](../src/nahctrack/) | Current public API and module entry point |
| [`src/chart/`](../src/chart/) | Shared implementation and CHART compatibility |
| [`noise.py`](../src/chart/_vendor/amem/noise.py) | CIAN covariance scaling |
| [`unified_iou.py`](../src/chart/_vendor/unified_iou.py) | Historical support and calibrated similarity |
| [`stagewise_tracker.py`](../src/chart/_vendor/stagewise_tracker.py) | Association order, policies and lifecycle integration |

Internal `amem` names come from the implementation lineage. NAHCTrack uses CIAN and HC-IoU, not the earlier STE/GCD variants. The [factorial ablation](ablation.md) tests whole stages. [E3](supplementary.md) instead fixes association and replaces only the noise mechanism: CIAN improves on fixed KF and has the lowest RoundaboutHD IDSW, while NSA-KF and DANKF-style attain higher HOTA. These controls do not change the released default.
