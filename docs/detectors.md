# CDFF-DETR detector

The [model release](https://github.com/judezhu408/NAHCTrack/releases/tag/cdff-detr-v1) provides the original **RoundaboutHD CDFF-DETR model with 12,310,280 parameters** as FP32 ONNX. The file contains the trained parameters and inference graph; no additional PyTorch checkpoint is required for inference.

| Model download | Preset | Training dataset | Detector classes | Tracking input |
|:--|:--|:--|:--|:--|
| [cdff_detr_roundhd.onnx](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) | `roundhd` | RoundaboutHD | car, bus, truck, motorcycle | all four classes |

UA-DETRAC and pruned weights, detector training code and CDFF-DETR-specific pruning configurations are not included. A separate [LAMP + DepGraph example](pruning.md) illustrates the general pruning method. The comparison tables retain the reported results for both datasets and detector settings. Other detectors can use the [detection-file interface](reproducibility.md).

## Download and run

Save the model to `weights/`. While the repository is private, use a GitHub account with access. With an authenticated GitHub CLI:

```bash
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --pattern "cdff_detr_roundhd.onnx" --dir weights
python -m pip install -e ".[detector]"
python examples/track_video.py --weights weights/cdff_detr_roundhd.onnx --dataset roundhd --source input.mp4 --frame-rate 15 --output runs/tracks.txt
```

For the paper's RoundaboutHD subset, use the [reproduction guide](roundabout_reproduction.md). It includes both ByteTrack and NAHCTrack, frame mappings and the evaluation protocol. The dataset flag selects class names and filtering, not a different model. The tracker parameter is 15 for RoundaboutHD; for other videos, set their actual frame rate. Without an override, the video example reads the source metadata.

The adapter also supports user-supplied compatible UA-DETRAC models with `--dataset ua`. Its paper setting is `--frame-rate 30`, distinct from the 25 FPS source rate; this parameter controls the lost-track buffer.

The default provider is `CPUExecutionProvider`. For CUDA or DirectML, install the corresponding ONNX Runtime package instead of the CPU package and pass `--provider CUDAExecutionProvider` or `--provider DmlExecutionProvider`. Hardware and provider affect speed.

```python
from nahctrack import NAHCTrack
from nahctrack.detector import CDFFDetector

detector = CDFFDetector("weights/cdff_detr_roundhd.onnx", dataset="roundhd")
tracker = NAHCTrack(frame_rate=15)
# image: a BGR uint8 NumPy array from cv2.imread or VideoCapture.
tracks = tracker.update(detector(image), image_shape=image.shape[:2])
```

## Inference convention

Input is stretched to **640 × 640** with bilinear interpolation, converted from BGR to RGB, normalized by 255, and stored as FP32 `[1, 3, 640, 640]`. This is a square resize, not letterboxing. The ONNX input is `images`; `predictions` has shape `[1, 300, 8]`: normalized `cx, cy, w, h` and four class scores.

Each query uses its highest-scoring class. Scores must be **strictly greater than 0.1**. Boxes are mapped back to original-image pixels without NMS. The dataset-specific class selection above follows the detector inputs used by the tracking experiments. RoundaboutHD's parking-region exclusions belong to evaluation, not detector inference.

The video example processes every decoded frame and writes ten columns: `frame, id, x, y, w, h, confidence, class_id, -1, -1`, with one-based frame numbers. The class ID is zero-based; map it to the target evaluator's class convention when needed. Detection and tracking use the original image coordinates.

The adapter and released inference model use the repository's AGPL-3.0 license and retained [third-party notices](../THIRD_PARTY_NOTICES.md). Other models supplied by users remain subject to their own source and licensing terms.
