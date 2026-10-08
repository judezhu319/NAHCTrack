# How CHART works

[README](../README.md) · [API](api.md) · [Evaluation](evaluation.md)

CHART extends ByteTrack with two kinds of evidence already available in tracking: the quality of a current detection and the history of accepted boxes. CIAN adapts Kalman noise. HC-IoU uses historical overlap during association. The state representation, track lifecycle and posterior-box output remain shared with the included baseline.

## CIAN: adapt uncertainty before and after association

<img src="../assets/cian.png" alt="CIAN: cached innovation changes prediction uncertainty; confidence changes observation weight" width="100%">

CIAN separates two signals in time:

1. **Before association**, the last accepted observation's normalized innovation controls the next prediction's process-noise multiplier.
2. **After a match**, the current detection confidence controls observation noise. A new innovation is computed using the baseline observation covariance and cached for a later prediction.

For a matched detection, the normalized innovation is

$$
\nu_t=\frac{1}{4}v_t^\top S_{0,t}^{-1}v_t,
\qquad S_{0,t}=H P_t^- H^\top+R_{0,t}.
$$

The process-noise multiplier for the next prediction is

$$
q_{t+1}=\operatorname{clip}\!\left(
\lambda_s(h)\operatorname{clip}(\sqrt{\nu_t},0.5,10),0.5,10\right),
$$

where the small-box factor is `0.7` for height below 64 pixels and `1` otherwise. It scales ByteTrack's height-dependent process covariance. A larger multiplier broadens prediction uncertainty; it does not directly displace the predicted mean.

The confidence-dependent observation multiplier is

$$
r_t=\operatorname{clip}\!\left(
\left(\frac{1+0.5}{1+c_t}\right)^{1.5},0.5,4\right),
\qquad R_t=r_tR_{0,t}.
$$

A weak detection therefore receives less weight in the state update. Ordinary matches and reactivated tracks use the same rule. New tracks start with `ν = 1`; unmatched tracks keep their last valid innovation. No future observation is used in a current prediction.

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

The two association stages use this shared evidence differently.

### High-score stage: identity recovery

For detection confidence above `0.45`, CHART begins with ByteTrack's score-weighted assignment and cost gate `0.8`.

History then refines admissible active-track assignments. A challenger must dominate the incumbent's historical overlap interval and satisfy the original cost and temporal-overlap gates. These edges are reassigned with reliability-weighted point support:

$$
J^{(H)}=(1-\rho)u+\rho\operatorname{clip}(T/\kappa,0,1).
$$

The dominance step uses `κ = 1`. Residual lost tracks receive two additional recovery passes: a fixed-area overlap bound, then forecast-calibrated HC-IoU. Earlier matches are protected. The fixed-area bound is a separate geometric recovery score; it is not the interval used by the low-score stage.

### Low-score stage: weak-observation screening

Only active tracks left unmatched are considered with detections satisfying `0.1 < confidence < 0.45`. The support interval is `[L/κ, U/κ]`, clipped to `[0, 1]`, with the median self-overlap reference.

An IoU inside the support interval is kept. An IoU above it is capped. An IoU below it is raised only when its current value is at least `0.5` and the track's lower bound exceeds every competing track's upper bound. Assignment uses the corrected similarity and ByteTrack's cost gate `0.5`.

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
