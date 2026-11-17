# Reproduce the RoundaboutHD comparison

[README](../README.md) · [Detector](detectors.md) · [Evaluation protocol](evaluation.md)

This package reproduces the **ByteTrack and NAHCTrack rows with original CDFF-DETR** on the paper's RoundaboutHD tracking subset. The release bundle supplies 1,800 frames per camera. The current script selects its second half, giving 900 frames per camera and 3,600 evaluation frames in total, with a fresh tracker instance at the half's first frame. The original detector has 12,310,280 parameters. No tracker training is needed.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ |
|:--|--:|--:|--:|--:|--:|
| ByteTrack | 68.80 | 67.37 | 74.00 | 79.32 | 58 |
| NAHCTrack | 77.79 | 77.00 | 81.53 | 84.63 | 38 |

These are the paper's rounded reference values. The target is accuracy under the shared evaluation protocol; runtime depends on the hardware and execution provider. The package does not reproduce the other baseline implementations or detector settings in the full comparison table.

## 1. Install and download

Use Python 3.10 for the pinned reproduction environment. Run from the repository root:

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[detector]"
gh release download roundabout-reproduction-v1 --repo judezhu408/NAHCTrack --pattern "roundabout_*.zip" --dir downloads
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --pattern "cdff_detr_roundhd.onnx" --dir weights
```

While the repository is private, `gh` must be signed in to an account with access. The files are also available from the [data Release](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1) and [model Release](https://github.com/judezhu408/NAHCTrack/releases/tag/cdff-detr-v1).

| Asset | Contents |
|:--|:--|
| `roundabout_tracking_subset.zip` | Annotations, frame mappings, detection caches, manifest and source/license information |
| `roundabout_images_cam01.zip` … `roundabout_images_cam04.zip` | Original JPEG images, one camera per archive |
| `cdff_detr_roundhd.onnx` | Original RoundaboutHD detector, FP32 ONNX, approximately 47.54 MiB |

The 7,200 JPEGs occupy approximately 5.64 GiB before packaging. Camera archives retain the original JPEG bytes and fit GitHub's per-asset size limit. All five data archives share the same top-level directory. Extract them into `data/`:

```bash
python -c "from pathlib import Path; import zipfile; [zipfile.ZipFile(p).extractall('data') for p in sorted(Path('downloads').glob('roundabout_*.zip'))]"
```

For cached-detection reproduction only, `python -m pip install -e .` is sufficient. Download and extract only `roundabout_tracking_subset.zip`; neither images nor the ONNX model are required. Use `--data` with the extracted directory, not an archive file.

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

## 3. Run the detector on the images

After extracting all five data archives:

```bash
python examples/reproduce_roundhd.py --data data/roundabout_tracking_subset --mode onnx --weights weights/cdff_detr_roundhd.onnx --provider CPUExecutionProvider --threads 4 --output runs/roundhd_onnx
```

This mode performs fresh FP32 inference on the original frames, then runs both trackers and the same evaluation. It also saves each camera’s fresh `detections.npz` for inspection. For GPU execution, install the corresponding ONNX Runtime package and select `CUDAExecutionProvider` or `DmlExecutionProvider`; see the [detector guide](detectors.md). Small floating-point differences can change detections near a threshold and affect subsequent associations. Compare this run with the cached reference rather than assuming that every backend produces identical detections.

An earlier release check compared fresh DirectML inference with the cache on the first 20 bundle frames. The current accuracy reproduction selects the later half. Use `--sequences cam01 --limit 20` with ONNX mode to check inference at the current starting frame.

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

Parking exclusions apply **only during evaluation** using [parking_protocol.json](../results/parking_protocol.json). Valid GT and its one-to-one IoU ≥ 0.5 matched predictions are protected; unprotected predictions in parking regions or sufficiently overlapping conflicting GT boxes are ignored. The images and tracker inputs are not masked. HOTA and AssA average 19 IoU thresholds, then four camera scores equally; MOTA and IDF1 use the same camera macro-average, while IDSW is summed. See the [full protocol](evaluation.md) for details.

## Data source and license

The source is **Lin, Yuqiang; Lockyer, Sam; Starwit Technologies GmbH (2025), RoundaboutHD**, University of Bath Research Data Archive, [doi:10.15125/BATH-01574](https://doi.org/10.15125/BATH-01574). The [official archive record](https://researchdata.bath.ac.uk/1574/) licenses `RoundaboutHD.zip` under MIT. The core archive includes `DATA_LICENSE.md` with source attribution and license information; the repository's AGPL-3.0 software license does not replace the dataset's MIT terms. Cite the dataset authors when using these frames and annotations. The [official project](https://github.com/siri-rouser/RoundaboutHD) provides the full dataset description and associated paper.
