# Reproduction scope

[README](../README.md) · [API](api.md) · [Evaluation](evaluation.md)

This release makes **NAHCTrack** runnable from detections without a detector checkpoint. Package **0.3.0** follows the November 1 Sensors manuscript and updates the tracking defaults while preserving the earlier CHART entry points. The reported traffic results also require detector outputs and dataset inputs that are not distributed here.

## Included and external components

| Component | Release status |
|:--|:--|
| CIAN and HC-IoU tracking code | Included |
| Matched ByteTrack baseline | Included |
| CSV inference and synthetic demo | Included |
| Tracker tests | Included |
| 88 comparison rows (22 configurations × four settings), 32 factorial ablation rows, 98 sensitivity points, detector and Jetson results | Included as CSV files with documented protocols |
| Detector weights, ONNX models and TensorRT engines | Not distributed |
| Detector training/compression pipeline | Outside this tracker release |
| Original videos, per-frame image collections and dataset annotations | Not distributed; obtain from the relevant data provider under its terms |
| Private detection caches and full experiment outputs | Not distributed |
| Complete Jetson camera/display application | Not distributed; scheduling and timing protocol documented |

CIAN and HC-IoU do not need learned tracker weights. Installing this package does not download a detector or ReID model. Paper illustrations may contain small scene examples; they do not provide the underlying evaluation image collections.

## 1. Check the local installation

Exact reference regression uses the tested dependency versions recorded in `configs/requirements-tested.txt`.

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
python -m nahctrack demo --output runs/demo
```

Use the generated SVG and track file to confirm that the public interface runs. The synthetic sequence tests the workflow; its output is not comparable to the reported traffic-dataset metrics.

## 2. Prepare detections from your own detector

Export one row per detection in this form:

```csv
frame,x1,y1,x2,y2,score,class_id
1,120,80,200,160,0.92,0
```

Use original-image pixel coordinates and calibrated detector scores in `[0, 1]`. The detector must retain sufficiently weak detections for ByteTrack's second stage; removing every detection below the high-score threshold prevents low-score continuation. Record the detector version, weights, confidence cutoff, preprocessing, resolution and frame range used for the export.

Input is ordered by frame. Missing frames are advanced as empty; use `--num-frames` to include an empty tail. Filter target classes before class-agnostic association when required by the task.

## 3. Make a paired tracker comparison

Run `NAHCTrack` and `ByteTrack` on the **same arrays**, with a fresh instance per sequence and identical lifecycle settings. Use the frame rate of the sequence. Do not run the detector independently for the two methods if its output can vary between calls.

Pass the resulting boxes and IDs to the same evaluator with identical class mapping, sequence range, ignore regions and matching thresholds. The [evaluation note](evaluation.md) describes the manuscript's selected sequences, annotation policy and metric aggregation.

A new detector or different annotation handling defines a new experiment. Exact reproduction of the aggregate numbers requires the original detector outputs, evaluated frames and evaluation configuration in addition to the tracker source. The public code enables independent tracker experiments; it does not by itself reproduce the undistributed detector outputs.

For the factorial ablation, select `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` or `ABC` through `TrackerConfig.from_ablation`. Run every configuration against the same detections with fresh sequence state. The [ablation note](ablation.md) defines A/B/C and publishes all combinations; the public [configuration source](../src/chart/config.py) specifies their switches. In particular, B enables the complete high-score policy, not an isolated change of IoU formula.

The reference data are [main tracking results](../results/paper_summary.csv), [component ablation](../results/ablation.csv), [current detector comparison](../results/detector_comparison.csv), [detector compression](../results/detector_compression.csv) and [Jetson replay timing](../results/jetson_replay.csv). Compression statistics document fixed checkpoints rather than providing a public retraining procedure. The [compression note](compression.md) identifies the current checkpoint structures and separates available resource measurements from manuscript transcriptions.

## 4. Measure the intended runtime

Choose and state the timing boundary. Running a tracker on cached detections measures tracker cost. Running fresh detection plus tracking measures pipeline cost. A decoded/displayed video loop adds further work. The paper uses separate [detector benchmark](evaluation.md#detector-and-embedded-measurements), [workstation tracking](evaluation.md) and [Jetson](deployment.md) protocols. The current tracker comparison reports tracking-stage time. Historical detection-plus-tracking tables retain their original timing boundaries in the archive. Separate detector-only, fixed-cache and deployment tables use different timing boundaries; do not subtract values across these batches to infer tracker cost.

For a useful comparison, keep the hardware, power mode, thread settings, detector, precision, batch size, source resolution, warm-up and frame set fixed. Report the number of measured frames and the measured total time. When stages overlap, report the interval between completed frames instead of summing stage times to claim throughput.

## Supplementary results and external experiment inputs

The current release publishes all 22 tracker configurations, the final eight-combination ablation and eight-parameter sensitivity results. The [protocols](evaluation.md) define shared detection inputs, sequence aggregation and the uniform RoundaboutHD parking-region rule. Parking-region filtering belongs to evaluation, not to `NAHCTrack.update`; it uses ground-truth protection and must not be presented as an online tracker operation.

The older E1–E4 tables remain in the [archive](../results/archive/README.md). They use different parameters or evaluation scopes and are not the current main comparison. The local experiment runners, private sequence paths, cached detections and alternative-noise patches are not packaged as a portable benchmark suite.

The [deployment note](deployment.md) separates same-batch replay statistics from earlier observations and the field demonstration. The embedded replay predates the final workstation parameter revision; it demonstrates the scheduling strategy and is not a new timing measurement of version 0.3.0.

## Manuscript metadata

The method name is **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking**. Publication metadata is pending. No DOI or journal acceptance is claimed. The GitHub repository is [judezhu408/NAHCTrack](https://github.com/judezhu408/NAHCTrack), and the code retains compatible legacy imports.
