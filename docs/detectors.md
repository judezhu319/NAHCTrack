# CDFF-DETR detectors

The [model release](https://github.com/judezhu408/NAHCTrack/releases/tag/cdff-detr-v1) provides the two original CDFF-DETR detectors used in the paper. Each FP32 ONNX file contains the trained parameters and inference graph. No additional PyTorch checkpoint is required for inference.

The two source checkpoints have **12,310,280 parameters** each. These are the original, unpruned models. Training code, pruned weights and CDFF-DETR-specific pruning configurations are not included; a separate [LAMP + DepGraph example](pruning.md) illustrates the general method.

| Model download | Preset | Training dataset | Detector classes | Default tracking input |
|:--|:--|:--|:--|:--|
| [cdff_detr_ua.onnx](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_ua.onnx) | `ua` | UA-DETRAC | car, bus, van, others | car only |
| [cdff_detr_roundhd.onnx](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) | `roundhd` | RoundaboutHD | car, bus, truck, motorcycle | all four classes |

Both original and pruned experimental results remain in the comparison tables. To use another detector, pass its detections through the [detection-file interface](reproducibility.md).

## Download and run

Save the desired asset to `weights/`. While the repository is private, sign in to GitHub with an account that has access. With an authenticated GitHub CLI, both files can be downloaded using:

```bash
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --pattern "cdff_detr_*.onnx" --dir weights
```

Run the corresponding model:

```bash
python -m pip install -e ".[detector]"
python examples/track_video.py --weights weights/cdff_detr_ua.onnx --dataset ua --source input.mp4 --frame-rate 30 --output runs/tracks.txt
python examples/track_video.py --weights weights/cdff_detr_roundhd.onnx --dataset roundhd --source input.mp4 --frame-rate 15 --output runs/tracks.txt
```

Match the model file to the dataset flag: the flag selects class names and filtering, not a different model. For paper reproduction, explicitly set the tracker parameter to **30 for UA-DETRAC and 15 for RoundaboutHD**. UA-DETRAC's source rate is 25 FPS; the reported tracking experiments used `frame_rate=30`, which controls the lost-track buffer. Changing that setting can change results. For other videos, use their actual frame rate. Without an override, the example reads video metadata.

The default provider is `CPUExecutionProvider`. For CUDA or DirectML, install the corresponding ONNX Runtime package instead of the CPU package and pass `--provider CUDAExecutionProvider` or `--provider DmlExecutionProvider`. Hardware and provider affect speed; the example does not imply a particular real-time rate.

```python
from nahctrack import NAHCTrack
from nahctrack.detector import CDFFDetector

detector = CDFFDetector("weights/cdff_detr_ua.onnx", dataset="ua")
tracker = NAHCTrack(frame_rate=30)
# image: a BGR uint8 NumPy array from cv2.imread or VideoCapture.
tracks = tracker.update(detector(image), image_shape=image.shape[:2])
```

## Inference convention

Input is stretched to **640 × 640** with bilinear interpolation, converted from BGR to RGB, normalized by 255, and stored as FP32 `[1, 3, 640, 640]`. This is a square resize, not letterboxing. The ONNX input is `images`; `predictions` has shape `[1, 300, 8]`: normalized `cx, cy, w, h` and four class scores.

Each query uses its highest-scoring class. Scores must be **strictly greater than 0.1**. Boxes are mapped back to original-image pixels without NMS. The dataset-specific class selection above follows the detector inputs used by the tracking experiments. RoundaboutHD's parking-region exclusions belong to evaluation, not detector inference.

The video example processes every decoded frame and writes ten columns: `frame, id, x, y, w, h, confidence, class_id, -1, -1`, with one-based frame numbers. The class ID is zero-based; map it to the target evaluator's class convention when needed. Detection and tracking use the original image coordinates.

The adapter and released inference models use the repository's AGPL-3.0 license and retained [third-party notices](../THIRD_PARTY_NOTICES.md). Other models supplied by users remain subject to their own source and licensing terms.
