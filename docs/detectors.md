# Local CDFF-DETR inference

**The weights of our CDFF-DETR detectors used in the paper are not yet publicly released.** You can train an open-source object detector on the corresponding datasets and pass its detections to NAHCTrack using the [detection-file interface](reproducibility.md). We plan to add our own detector to this repository in a future update.

The optional adapter runs compatible local FP32 ONNX exports of the original CDFF-DETR detectors. The two source checkpoints used in the experiments have **12,310,280 parameters** each. The adapter contains inference code, not a model or a detector-training pipeline.

| Model preset | Training dataset | Detector classes | Default tracking input |
|:--|:--|:--|:--|
| `ua` | UA-DETRAC | car, bus, van, others | car only |
| `roundhd` | RoundaboutHD | car, bus, truck, motorcycle | all four classes |

The repository's tracking comparison retains both original and pruned experimental results. Running the detector example requires a local model that follows the interface below; alternatively, supply detection arrays or CSV files directly to the tracker.

## Run a local model

Replace the model path with your compatible local ONNX file:

```bash
python -m pip install -e ".[detector]"
python examples/track_video.py --weights /path/to/local_model.onnx --dataset ua --source input.mp4 --output runs/tracks.txt
```

For a compatible RoundaboutHD model, use `--dataset roundhd`. Match the file to the dataset flag: the flag selects class names and filtering, not a different model. The example reads the video FPS; use `--frame-rate 25` (UA-DETRAC) or `--frame-rate 15` (RoundaboutHD) when input metadata is unavailable or incorrect.

The default provider is `CPUExecutionProvider`. For CUDA or DirectML, install the corresponding ONNX Runtime package instead of the CPU package and pass `--provider CUDAExecutionProvider` or `--provider DmlExecutionProvider`. Hardware and provider affect speed; the example does not imply a particular real-time rate.

```python
from nahctrack import NAHCTrack
from nahctrack.detector import CDFFDetector

detector = CDFFDetector("/path/to/local_model.onnx", dataset="ua")
tracker = NAHCTrack(frame_rate=25)
# image: a BGR uint8 NumPy array from cv2.imread or VideoCapture.
tracks = tracker.update(detector(image), image_shape=image.shape[:2])
```

## Inference convention

Input is stretched to **640 × 640** with bilinear interpolation, converted from BGR to RGB, normalized by 255, and stored as FP32 `[1, 3, 640, 640]`. This is a square resize, not letterboxing. The ONNX input is `images`; `predictions` has shape `[1, 300, 8]`: normalized `cx, cy, w, h` and four class scores.

Each query uses its highest-scoring class. Scores must be **strictly greater than 0.1**. Boxes are mapped back to original-image pixels without NMS. The dataset-specific class selection above follows the detector inputs used by the tracking experiments. RoundaboutHD's parking-region exclusions belong to evaluation, not detector inference.

The video example processes every decoded frame and writes ten columns: `frame, id, x, y, w, h, confidence, class_id, -1, -1`, with one-based frame numbers. The class ID is zero-based; map it to the target evaluator's class convention when needed. Detection and tracking use the original image coordinates.

The published adapter uses the repository's AGPL-3.0 license and retained third-party notices. Any locally supplied model remains subject to its own source and licensing terms.
