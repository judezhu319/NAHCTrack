# Original CDFF-DETR detectors

The `cdff-detr-v1` release provides two trained, **unpruned** CDFF-DETR detectors as FP32 ONNX files. Both source checkpoints have **12,310,280 parameters**. The weights are included in the ONNX graphs; no additional PyTorch checkpoint or custom Ultralytics installation is needed for inference.

| File | Training dataset | Detector classes | Default tracking input |
|:--|:--|:--|:--|
| `cdff_detr_ua.onnx` | UA-DETRAC | car, bus, van, others | car only |
| `cdff_detr_roundhd.onnx` | RoundaboutHD | car, bus, truck, motorcycle | all four classes |

Pruned checkpoints and detector training code are not included. The repository's tracking comparison retains both original and pruned experimental results.

## Download and run

While the repository is private, use a GitHub account with access to download its release assets:

```bash
gh auth login
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --dir weights
python -m pip install -e ".[detector]"
python examples/track_video.py --weights weights/cdff_detr_ua.onnx --dataset ua --source input.mp4 --output runs/tracks.txt
```

For RoundaboutHD, use `weights/cdff_detr_roundhd.onnx` and `--dataset roundhd`. Match the file to the dataset flag: the flag selects class names and filtering, not a different model. The example reads the video FPS; use `--frame-rate 25` (UA-DETRAC) or `--frame-rate 15` (RoundaboutHD) when input metadata is unavailable or incorrect.

The default provider is `CPUExecutionProvider`. For CUDA or DirectML, install the corresponding ONNX Runtime package instead of the CPU package and pass `--provider CUDAExecutionProvider` or `--provider DmlExecutionProvider`. Hardware and provider affect speed; the example does not imply a particular real-time rate.

```python
from nahctrack import NAHCTrack
from nahctrack.detector import CDFFDetector

detector = CDFFDetector("weights/cdff_detr_ua.onnx", dataset="ua")
tracker = NAHCTrack(frame_rate=25)
# image: a BGR uint8 NumPy array from cv2.imread or VideoCapture.
tracks = tracker.update(detector(image), image_shape=image.shape[:2])
```

## Inference convention

Input is stretched to **640 × 640** with bilinear interpolation, converted from BGR to RGB, normalized by 255, and stored as FP32 `[1, 3, 640, 640]`. This is a square resize, not letterboxing. The ONNX input is `images`; `predictions` has shape `[1, 300, 8]`: normalized `cx, cy, w, h` and four class scores.

Each query uses its highest-scoring class. Scores must be **strictly greater than 0.1**. Boxes are mapped back to original-image pixels without NMS. The dataset-specific class selection above follows the detector inputs used by the tracking experiments. RoundaboutHD's parking-region exclusions belong to evaluation, not detector inference.

The video example processes every decoded frame and writes ten columns: `frame, id, x, y, w, h, confidence, class_id, -1, -1`, with one-based frame numbers. The class ID is zero-based; map it to the target evaluator's class convention when needed. Detection and tracking use the original image coordinates.

The ONNX files omit source-machine paths and training records. They are inference exports of the trained detectors, not a detector-training release. They use the repository's AGPL-3.0 license and its retained third-party notices.
