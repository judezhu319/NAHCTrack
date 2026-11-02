"""Inference for the two original CDFF-DETR ONNX checkpoints."""
from pathlib import Path

import cv2
import numpy as np


CLASS_NAMES = {
    "ua": ("car", "bus", "van", "others"),
    "roundhd": ("car", "bus", "truck", "motorcycle"),
}


def preprocess(image: np.ndarray) -> np.ndarray:
    """Stretch a BGR image to 640 x 640 and return float32 RGB NCHW."""
    if image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("Expected a nonempty H x W x 3 BGR image")
    resized = cv2.resize(image, (640, 640), interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(resized[:, :, ::-1].transpose(2, 0, 1)[None]).astype(np.float32) / 255.0


def decode(prediction: np.ndarray, image_shape: tuple[int, int], *,
           confidence: float = 0.1, classes: tuple[int, ...] | None = None) -> np.ndarray:
    """Decode normalized center-size boxes; retain max-class scores without NMS."""
    pred = np.asarray(prediction)[0]
    labels = pred[:, 4:].argmax(axis=1)
    scores = pred[np.arange(len(pred)), 4 + labels]
    keep = scores > confidence
    if classes is not None:
        keep &= np.isin(labels, classes)
    centers, sizes = pred[keep, :2], pred[keep, 2:4]
    boxes = np.concatenate((centers - sizes / 2, centers + sizes / 2), axis=1)
    height, width = image_shape
    boxes *= np.array([width, height, width, height])
    return np.column_stack((boxes, scores[keep], labels[keep])).astype(np.float32)


class CDFFDetector:
    """Original detector inference with the paper's class-selection convention.

    ``ua`` retains cars (class 0); ``roundhd`` retains all four detector classes.
    Returned rows are ``x1, y1, x2, y2, confidence, class_id`` in image pixels.
    """

    def __init__(self, weights: str | Path, *, dataset: str,
                 providers: list[str] | None = None, threads: int = 1):
        if dataset not in CLASS_NAMES:
            raise ValueError("dataset must be 'ua' or 'roundhd'")
        if threads < 1:
            raise ValueError("threads must be positive")
        import onnxruntime as ort

        self.class_names = CLASS_NAMES[dataset]
        self.classes = (0,) if dataset == "ua" else None
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(weights), sess_options=options,
            providers=providers or ["CPUExecutionProvider"],
        )

    def __call__(self, image: np.ndarray) -> np.ndarray:
        prediction = self.session.run(None, {"images": preprocess(image)})[0]
        return decode(prediction, image.shape[:2], classes=self.classes)
