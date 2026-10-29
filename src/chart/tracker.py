"""Small detector-independent interface to the frozen NAHCTrack implementation."""
from numbers import Real
from threading import Lock
from types import MappingProxyType

import numpy as np

from .config import TrackerConfig
from ._vendor.boxmot.trackers.bytetrack.basetrack import BaseTrack
from ._vendor.boxmot.trackers.bytetrack.bytetrack import ByteTrack as _ByteTrack
from ._vendor.differentiated_tracker import ResearchConfig
from ._vendor.fast_geometry import install
from ._vendor.unified_iou import UnifiedIoUTracker


# The frozen implementation caches geometry for a frame and uses a class-level
# ID counter. Serialize that small section so independent streams remain exact.
install()
_UPDATE_LOCK = Lock()


def _validate_detections(detections):
    try:
        dets = np.asarray(detections)
    except (TypeError, ValueError) as exc:
        raise ValueError("Detections must be a numeric N x 6 array") from exc
    if dets.shape == (0,):
        dets = np.empty((0, 6), dtype=np.float32)
    if dets.ndim != 2 or dets.shape[1] != 6 or dets.dtype.kind not in "iuf":
        raise ValueError("Detections must be a numeric N x 6 xyxy/score/class array")
    if not np.isfinite(dets).all():
        raise ValueError("Detections must contain only finite values")
    if (dets[:, 2:4] <= dets[:, :2]).any():
        raise ValueError("Boxes must have x2 > x1 and y2 > y1")
    if ((dets[:, 4] < 0) | (dets[:, 4] > 1)).any():
        raise ValueError("Detection scores must be in [0, 1]")
    classes = dets[:, 5]
    if ((classes < 0) | (classes != np.floor(classes))).any():
        raise ValueError("Class IDs must be non-negative integers")
    # Preserve float32/float64 detector precision. Integers need floating-point
    # storage because prediction and association operate in image coordinates.
    return dets.astype(np.float64) if dets.dtype.kind in "iu" else dets.copy()


def _validate_image_shape(image_shape):
    try:
        if len(image_shape) != 2:
            raise ValueError
        height, width = image_shape
        if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, Real)
               or not np.isfinite(v) or v <= 0 or int(v) != v
               for v in (height, width)):
            raise ValueError
        return int(height), int(width)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("image_shape must be (height, width) with positive integer dimensions") from exc


class _Tracker:
    def __init__(self, frame_rate: float, config: TrackerConfig):
        if (isinstance(frame_rate, (bool, np.bool_)) or not isinstance(frame_rate, Real)
                or not np.isfinite(frame_rate) or frame_rate <= 0):
            raise ValueError("frame_rate must be a positive finite number")
        if not isinstance(config, TrackerConfig):
            raise TypeError("config must be a TrackerConfig")
        self.frame_rate = float(frame_rate)
        self.config = config
        self.parameters = MappingProxyType(dict(
            min_conf=.1, track_thresh=.45, match_thresh=.8,
            track_buffer=25, frame_rate=self.frame_rate, per_class=False))
        self.reset()

    def reset(self) -> None:
        """Clear the stream, including history, frame count, and track IDs."""
        with _UPDATE_LOCK:
            if self.config.ablation == "baseline":
                self._backend = _ByteTrack(**self.parameters)
            else:
                research = ResearchConfig(
                    self.config.cian,
                    "unified_high_3" if self.config.high_stage else "iou",
                    "unified_low_3" if self.config.low_stage else "iou")
                self._backend = UnifiedIoUTracker(research=research, **self.parameters)
            self._id_count = 0

    @property
    def frame_id(self) -> int:
        """Number of processed frames, including frames with no detections."""
        return self._backend.frame_count

    @property
    def stage_counts(self) -> dict:
        """NAHCTrack cumulative match counters; empty for native ByteTrack."""
        return dict(getattr(self._backend, "stage_counts", {}))

    def update(self, detections, image_shape) -> np.ndarray:
        """Advance one frame and return confirmed posterior tracks as N x 8.

        Input columns: ``x1, y1, x2, y2, score, class_id`` in original pixels.
        Output columns: ``x1, y1, x2, y2, track_id, score, class_id, det_index``.
        Empty input advances prediction/lifecycle. Coordinates are not rescaled.
        Class labels are carried through; paper association is class-agnostic.
        Input validation completes before tracker state is changed.
        """
        dets = _validate_detections(detections)
        height, width = _validate_image_shape(image_shape)
        # Only image dimensions are used by this geometry-only tracker.
        image = np.broadcast_to(np.zeros((1, 1, 3), dtype=np.uint8), (height, width, 3))
        with _UPDATE_LOCK:
            previous_count = BaseTrack._count
            BaseTrack._count = self._id_count
            try:
                rows = self._backend.update(dets, image)
                self._id_count = BaseTrack._count
            finally:
                BaseTrack._count = previous_count
        return np.asarray(rows).reshape(-1, 8).copy()


class NAHCTrack(_Tracker):
    """Noise-adaptive and history-calibrated tracking.

    ``NAHCTrack()`` runs the complete paper method. For a factorial ablation use,
    for example, ``NAHCTrack(config=TrackerConfig.from_ablation("AB"))``.
    """

    def __init__(self, frame_rate: float = 30, *, config: TrackerConfig | None = None):
        super().__init__(frame_rate, TrackerConfig() if config is None else config)


# Keep the original import and class name available to existing integrations.
CHART = NAHCTrack


class ByteTrack(_Tracker):
    """Paper ByteTrack reference with the same thresholds and lifecycle budget."""

    def __init__(self, frame_rate: float = 30):
        super().__init__(frame_rate, TrackerConfig(False, False, False))
