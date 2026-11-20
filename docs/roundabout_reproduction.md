# Reproduce the RoundaboutHD comparison

[README](../README.md) · [Detector](detectors.md) · [Evaluation protocol](evaluation.md)

This package reproduces the **ByteTrack and NAHCTrack accuracy results with the original CDFF-DETR detector** in Table 4. Each of the four RoundaboutHD cameras is an independent tracking sequence. Evaluation uses the last 900 frames of each 1,800-frame clip, with a fresh tracker at the first evaluated frame. The 3,600 frames contain 25,416 valid vehicle annotations and 133 vehicle identities. The released detector has 12,310,280 parameters.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ |
|:--|--:|--:|--:|--:|--:|
| ByteTrack | 68.80 | 67.37 | 74.00 | 79.32 | 58 |
| NAHCTrack | 77.79 | 77.00 | 81.53 | 84.63 | 38 |

The values above are rounded to the precision reported in the paper. The script checks these five accuracy metrics. Table 4 reports tracking time separately in ms/frame.

## 1. Install and download the tracking subset

For the shortest path to the reference results, use the supplied detections. From the repository root, run the following commands with Python 3.10 and a GitHub CLI account with access to the repository.

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e .
gh release download roundabout-reproduction-v1 --repo judezhu408/NAHCTrack --pattern "roundabout_tracking_subset.zip" --dir downloads
python -m zipfile -e downloads/roundabout_tracking_subset.zip data
```

The [RoundaboutHD subset archive](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1) includes the detection caches, ground truth, frame mappings and source attribution for this evaluation. The four image archives and the detector are needed only for fresh inference.

## 2. Reproduce tracking from the supplied detections

```bash
python examples/reproduce_roundhd.py --data data/roundabout_tracking_subset --output runs/roundhd_cached
```

The default mode runs both trackers from the same original-CDFF-DETR detection caches on bundle frames 901–1800 of all four cameras. Each tracker starts afresh at bundle frame 901. GT and output frames are rebased to 1–900, with no earlier-half warm-up. This isolates tracking and evaluation from numerical differences in detector runtimes.

The output directory contains:

- `summary.json`: aggregate metrics, paper reference values, differences and `matches_paper_rounding`.
- `sequence_metrics.csv`: per-camera metrics.
- `camXX/ByteTrack.txt` and `camXX/NAHCTrack.txt`: unfiltered trajectories, with `*.evaluation.json` recording the evaluation filtering.

The complete 3,600-frame cached run has been verified for both trackers. All five aggregate metrics match the unrounded reference values exactly. Use `matches_paper_rounding` to check a local run against the displayed paper values. A short run with `--sequences cam01 --limit 20` checks execution on a prefix. The output summary records the selected bundle range, original-video range and per-camera frame counts.

## 3. Generate fresh detections with the released model

Complete step 1, then download the [original RoundaboutHD model](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) and the four camera archives from the same data release. The image archives contain the original 7,200 JPEGs (approximately 5.64 GiB extracted). The script reads only the selected half of each sequence.

```bash
python -m pip install -e ".[detector]"
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --pattern "cdff_detr_roundhd.onnx" --dir weights
gh release download roundabout-reproduction-v1 --repo judezhu408/NAHCTrack --pattern "roundabout_images_cam*.zip" --dir downloads
python -m zipfile -e downloads/roundabout_images_cam01.zip data
python -m zipfile -e downloads/roundabout_images_cam02.zip data
python -m zipfile -e downloads/roundabout_images_cam03.zip data
python -m zipfile -e downloads/roundabout_images_cam04.zip data
python examples/reproduce_roundhd.py --data data/roundabout_tracking_subset --mode onnx --weights weights/cdff_detr_roundhd.onnx --provider CPUExecutionProvider --threads 4 --output runs/roundhd_onnx
```

This mode performs fresh FP32 inference on the original frames, then runs both trackers and the same evaluation. It also saves each camera’s fresh `detections.npz` for inspection. For GPU execution, install the corresponding ONNX Runtime package and select `CUDAExecutionProvider` or `DmlExecutionProvider`; see the [detector guide](detectors.md). Small floating-point differences can change detections near a threshold and affect subsequent associations. Compare this run with the cached reference rather than assuming that every backend produces identical detections.

A fresh DirectML run on the first 20 evaluated cam01 frames (source indices 8100–8119) produced the same detection counts, boxes, scores and classes as the supplied cache on every frame. Both trackers and the evaluator completed the run. To repeat this check, set `--provider DmlExecutionProvider --threads 1` and add `--sequences cam01 --limit 20`. The full four-camera accuracy comparison above uses cached detections.

## Subset and evaluation

The package retains cam01–cam04, each with **1,800 frames at 3840 × 2160 and 15 FPS**. Its zero-based source-video frames **7200–8999** map to bundle frames **1–1800**. The current paper evaluates source frames **8100–8999**, corresponding to bundle frames **901–1800**. Version 0.6.0 selects these 900 frames and rebases them to output frames **1–900**. The `frames.csv` files retain the original mapping. The archive's `expected_metrics.json` records the earlier 1,800-frame evaluation. Current half-sequence reference values come from this repository's [ablation CSV](../results/ablation.csv), which the reproduction script reads automatically.

```text
roundabout_tracking_subset/
  manifest.json
  detections/cam01.npz ... cam04.npz
  images/test/cam01/cam01_007200.jpg ...
  tracking/test/cam01/frames.csv
  tracking/test/cam01/gt/gt.txt
  ... cam02, cam03, cam04
```

Detector images are directly resized to 640 × 640, converted from BGR to RGB and normalized by 255. Boxes are mapped back to original pixels; all four vehicle classes enter tracking. Both trackers use the 0.65 high-confidence split and `frame_rate=15`.

In cam04, six frame–identity pairs each have two conflicting annotations. The evaluator sets aside all 12 rows. The resulting valid annotation counts for cam01 through cam04 are 5,752, 4,812, 7,638 and 7,214, with 29, 23, 44 and 37 identities, respectively. All four vehicle classes are evaluated as one.

Parking exclusions apply **only during evaluation** using [parking_protocol.json](../results/parking_protocol.json). One-to-one predictions matched to valid GT at IoU ≥ 0.5 are protected. Among the remaining predictions, the evaluator ignores those whose centers fall within a parking polygon or whose overlap with a conflicting box exceeds half the prediction area. HOTA and AssA average 19 IoU thresholds within each camera. HOTA, AssA, MOTA and IDF1 then receive equal camera weights, and IDSW is summed. See the [full protocol](evaluation.md).

## Data source and license

The source is **Lin, Yuqiang; Lockyer, Sam; Starwit Technologies GmbH (2025), RoundaboutHD**, University of Bath Research Data Archive, [doi:10.15125/BATH-01574](https://doi.org/10.15125/BATH-01574). The [official archive record](https://researchdata.bath.ac.uk/1574/) licenses `RoundaboutHD.zip` under MIT. The core archive includes `DATA_LICENSE.md` with source attribution and license information; the repository's AGPL-3.0 software license does not replace the dataset's MIT terms. Cite the dataset authors when using these frames and annotations. The [official project](https://github.com/siri-rouser/RoundaboutHD) provides the full dataset description and associated paper.
