# Reproduction scope

[README](../README.md) · [API](api.md) · [Evaluation](evaluation.md)

This release makes the **CHART tracking algorithm** runnable without a detector checkpoint. It accepts frame-by-frame detections and exposes a ByteTrack baseline with the same interface. Documentation, figures and reported tables follow manuscript **v31**; the code package remains **0.1.0**. Tracking code and tracking results are unchanged from revision 29. The reported paper results use detector checkpoints and experimental inputs that are not distributed here.

## Included and external components

| Component | Release status |
|:--|:--|
| CIAN and HC-IoU tracking code | Included |
| Matched ByteTrack baseline | Included |
| CSV inference and synthetic demo | Included |
| Tracker tests | Included |
| Aggregate paper results, all 32 ablation settings, ten detector configurations and compression statistics | Included as CSV files with documented protocols |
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
python -m chart demo --output runs/demo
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

Run `CHART` and `ByteTrack` on the **same arrays**, with a fresh instance per sequence and identical lifecycle settings. Use the frame rate of the sequence. Do not run the detector independently for the two methods if its output can vary between calls.

Pass the resulting boxes and IDs to the same evaluator with identical class mapping, sequence range, ignore regions and matching thresholds. The [evaluation note](evaluation.md) describes the manuscript's selected sequences, annotation policy and metric aggregation.

A new detector or different annotation handling defines a new experiment. Exact reproduction of the aggregate numbers requires the original detector outputs, evaluated frames and evaluation configuration in addition to the tracker source. The public code enables independent tracker experiments; it does not by itself reproduce the undistributed detector outputs.

For the factorial ablation, select `baseline`, `A`, `B`, `C`, `AB`, `AC`, `BC` or `ABC` through `TrackerConfig.from_ablation`. Run every configuration against the same detections with fresh sequence state. The [ablation note](ablation.md) defines A/B/C and publishes all combinations; the public [configuration source](../src/chart/config.py) specifies their switches. In particular, B enables the complete high-score policy, not an isolated change of IoU formula.

The reference data are [main tracking results](../results/paper_summary.csv), [component ablation](../results/ablation.csv), [five-detector comparison](../results/detector_comparison.csv), [detector compression](../results/detector_compression.csv) and [Jetson replay timing](../results/jetson_replay.csv). Compression statistics document fixed checkpoints rather than providing a public retraining procedure. The RoundaboutHD pair includes a `Faster_Block`/`CGLU` difference as well as pruning.

## 4. Measure the intended runtime

Choose and state the timing boundary. Running a tracker on cached detections measures tracker cost. Running fresh detection plus tracking measures pipeline cost. A decoded/displayed video loop adds further work. The paper uses separate [detector benchmark](evaluation.md#detector-comparison-protocol), [workstation tracking](evaluation.md#workstation-timing) and [Jetson](deployment.md) protocols. The v31 detector table and tracking tables use different timing batches; detector-only measurements cannot be subtracted from those tracking totals to recover tracker-only cost.

For a useful comparison, keep the hardware, power mode, thread settings, detector, precision, batch size, source resolution, warm-up and frame set fixed. Report the number of measured frames and the measured total time. When stages overlap, report the interval between completed frames instead of summing stage times to claim throughput.

## Manuscript metadata

The manuscript title is **CHART: Confidence- and History-Aware Real-Time Tracking for Roadside Vehicles**. Publication metadata is pending. The repository does not assign a DOI, journal acceptance status or placeholder author identity. Citation metadata should be added after the public paper record is available.
