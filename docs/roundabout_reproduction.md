# Reproduce the RoundaboutHD comparison

[README](../README.md) · [Detector](detectors.md) · [Evaluation protocol](evaluation.md)

This package reproduces the **ByteTrack and NAHCTrack rows with original CDFF-DETR** on the paper's RoundaboutHD tracking subset. It supplies the same 7,200-frame selection, annotations and detector inputs. The original detector has 12,310,280 parameters. No tracker training is needed.

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ |
|:--|--:|--:|--:|--:|--:|
| ByteTrack | 67.60 | 65.79 | 72.38 | 77.01 | 102 |
| NAHCTrack | 76.60 | 75.82 | 79.91 | 82.89 | 67 |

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

The default mode runs both trackers from the same original-CDFF-DETR detection caches on all four cameras. Each tracker starts afresh per camera. This isolates tracking and evaluation from numerical differences in detector runtimes.

The output directory contains:

- `summary.json`: aggregate metrics, paper reference values, differences and `matches_paper_rounding`.
- `sequence_metrics.csv`: per-camera metrics.
- `camXX/ByteTrack.txt` and `camXX/NAHCTrack.txt`: unfiltered trajectories, with `*.evaluation.json` recording the evaluation filtering.

Use `matches_paper_rounding` to check whether the complete four-camera run agrees with the displayed paper values. A short run with `--sequences cam01 --limit 20` checks execution only and does not produce a full-table comparison. The released bundle was checked over all 7,200 frames: both trackers matched all five reference metrics before rounding.

## 3. Run the detector on the images

After extracting all five data archives:

```bash
python examples/reproduce_roundhd.py --data data/roundabout_tracking_subset --mode onnx --weights weights/cdff_detr_roundhd.onnx --provider CPUExecutionProvider --threads 4 --output runs/roundhd_onnx
```

This mode performs fresh FP32 inference on the original frames, then runs both trackers and the same evaluation. It also saves each camera’s fresh `detections.npz` for inspection. For GPU execution, install the corresponding ONNX Runtime package and select `CUDAExecutionProvider` or `DmlExecutionProvider`; see the [detector guide](detectors.md). Small floating-point differences can change detections near a threshold and affect subsequent associations. Compare this run with the cached reference rather than assuming that every backend produces identical detections.

Release validation also ran fresh inference on the first 20 cam01 frames with DirectML: detection counts, classes, box coordinates and scores matched the supplied cache exactly. This short inference check is separate from the complete cached-detection evaluation above.

## Subset and evaluation

The package uses cam01–cam04, each with **1,800 frames at 3840 × 2160 and 15 FPS**. Source video frames are zero-based **7200–8999** and map to local tracking frames **1–1800**. The `frames.csv` files record this mapping. It is the evaluated tracking subset, not the full RoundaboutHD dataset or a detector training set.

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
