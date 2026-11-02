# NAHCTrack

**Noise-Adaptive and History-Calibrated Tracking for roadside vehicles.**

[English](README.md) · [简体中文](README.zh-CN.md) · [Method](docs/method.md) · [Detectors](docs/detectors.md) · [Results](docs/results.md) · [API](docs/api.md)

NAHCTrack extends ByteTrack with **CIAN**, which adapts Kalman process and observation noise, and **HC-IoU**, which calibrates association using accepted box histories. The tracker needs no appearance network or learned tracker weights.

<img src="assets/overview.png" alt="NAHCTrack: noise-adaptive prediction and history-calibrated association" width="100%">

## Installation

Python 3.10 or later:

```bash
git clone --depth 1 https://github.com/judezhu408/NAHCTrack.git
cd NAHCTrack
python -m pip install -e .
python -m nahctrack demo --output runs/demo
```

The synthetic demo runs without a detector. See [reproduction](docs/reproducibility.md) for the tested dependencies and experiment setup.

## Tracking

```python
import numpy as np
from nahctrack import NAHCTrack

tracker = NAHCTrack(frame_rate=25)
# x1, y1, x2, y2, confidence, class_id in original-image pixels.
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# x1, y1, x2, y2, track_id, confidence, class_id, detection_index.
```

Call `update` once per frame, including empty frames. Select the target classes before association and reset the tracker between videos. A matched `ByteTrack` baseline and all eight component configurations use the same interface; see the [API](docs/api.md).

To track detections stored in CSV:

```bash
python -m nahctrack track --detections examples/detections.csv --output runs/tracks.txt --height 540 --width 960 --frame-rate 30 --num-frames 180
```

## CDFF-DETR detectors

The release provides the two **unpruned CDFF-DETR detectors, approximately 12.3M parameters each**, used for UA-DETRAC and RoundaboutHD, as FP32 ONNX weights with inference code. Pruned detector weights are not included.

```bash
python -m pip install -e ".[detector]"
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --dir weights
python examples/track_video.py --weights weights/cdff_detr_ua.onnx --dataset ua --source input.mp4 --output runs/tracks.txt
```

For RoundaboutHD, use `cdff_detr_roundhd.onnx` and `--dataset roundhd`. The [detector guide](docs/detectors.md) describes downloads, preprocessing and outputs.

## Results

The table shows the included ByteTrack baseline → NAHCTrack with the original CDFF-DETR detectors.

| Dataset | HOTA ↑ | AssA ↑ | IDF1 ↑ | ID switches ↓ |
|:--|--:|--:|--:|--:|
| UA-DETRAC | 74.59 → **80.96** | 74.85 → **80.98** | 90.77 → **94.08** | 5 → **2** |
| RoundaboutHD | 67.60 → **76.60** | 65.79 → **75.82** | 77.01 → **82.89** | 102 → **67** |

Results use four views per dataset. Percentage metrics are equally averaged over views; IDSW is summed. These views also informed parameter development. RoundaboutHD uses the documented [parking-region evaluation rule](docs/evaluation.md). NAHCTrack takes 13.14 / 36.26 ms per frame in the two settings above; this measures **tracking only**, excluding detection, decoding and display.

The [complete comparison](docs/results.md) retains all 22 configurations and four dataset–detector settings reported in the manuscript, including the pruned-detector experiments. [CSV results](results/) also contain the component ablation and parameter sensitivity studies.

## Development and citation

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The code accompanies the NAHCTrack manuscript. Publication metadata and a paper link will be added when available. Use **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking** when referring to this implementation.

The implementation builds on [ByteTrack](https://github.com/FoundationVision/ByteTrack) and [BoxMOT](https://github.com/mikel-brostrom/boxmot). Code is distributed under [AGPL-3.0](LICENSE); retained upstream licenses are listed in [third-party notices](THIRD_PARTY_NOTICES.md). Legacy `chart` imports and `chart-mot` commands remain available.
