"""CIAN with stage-specific ByteTrack association (AABB only).

Lifecycle adapted from BoxMOT ByteTrack, Mikel Brostrom, AGPL-3.0.
Keeps upstream thresholds, confirmation and duplicate removal unchanged.
No global monkey patches, STE, ReID, homography or motion-association gate.
DIoU / CIoU / GIoU / buffered IoU retain their published geometric meaning.
"""
from collections import deque
from dataclasses import dataclass

import numpy as np

from chart._vendor.amem.config import AMEMConfig
from chart._vendor.amem.noise import apply_small_target, q_scale_from_consistency, r_scale_from_conf
from chart._vendor.boxmot.motion.kalman_filters.xyah import KalmanFilterXYAH
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState
from chart._vendor.boxmot.trackers.bytetrack.bytetrack import (
    ByteTrack, STrack, joint_stracks, sub_stracks, remove_duplicate_stracks,
)
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance, linear_assignment
from chart._vendor.boxmot.utils.iou import AssociationFunction


@dataclass(frozen=True)
class StageConfig:
    cian: bool = True
    first: bool = True
    second: bool = True
    first_metric: str = "diou"
    second_metric: str = "biou"
    buffer_ratio: float = 0.10


class AdaptiveKF(KalmanFilterXYAH):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.q_scales = None
        self.measurement_conf = cfg.c0

    def _get_multi_process_noise_std(self, mean):
        pos, vel = super()._get_multi_process_noise_std(mean)
        scale = np.sqrt(self.q_scales) if self.q_scales is not None else 1.0
        return np.asarray(pos) * scale, np.asarray(vel) * scale

    def project(self, mean, covariance, confidence=0.0):
        std = np.asarray(self._get_measurement_noise_std(mean, confidence))
        scale = r_scale_from_conf(self.measurement_conf, self.cfg)
        return (np.dot(self._update_mat, mean),
                self._update_mat @ covariance @ self._update_mat.T + np.diag(std**2 * scale))


class ObservedSTrack(STrack):
    def __init__(self, det, max_obs, cfg):
        super().__init__(det, max_obs, is_obb=False)
        self.cfg = cfg
        self.consistency = 1.0
        self.observations = deque(maxlen=8)

    def activate(self, kalman_filter, frame_id):
        super().activate(AdaptiveKF(self.cfg), frame_id)
        self.observations.append((frame_id, self.xyah.copy()))

    def _before_observation(self, detection):
        kf = self.kalman_filter
        # Normalize with neutral R, then apply the current detection's R at update.
        kf.measurement_conf = self.cfg.c0
        if self.cfg.cian_active:
            self.consistency = float(kf.gating_distance(
                self.mean, self.covariance, detection.xyah[None],
                only_position=False, metric="maha")[0]) / 4.0
        kf.measurement_conf = float(detection.conf)

    def _after_observation(self, detection, frame_id):
        self.kalman_filter.measurement_conf = self.cfg.c0
        self.observations.append((frame_id, detection.xyah.copy()))

    def update(self, new_track, frame_id):
        self._before_observation(new_track)
        super().update(new_track, frame_id)
        self._after_observation(new_track, frame_id)

    def re_activate(self, new_track, frame_id, new_id=False):
        self._before_observation(new_track)
        super().re_activate(new_track, frame_id, new_id)
        self._after_observation(new_track, frame_id)


def buffered_boxes(boxes, ratio):
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    extra = (boxes[:, 2:] - boxes[:, :2]) * ratio
    return np.concatenate((boxes[:, :2] - extra, boxes[:, 2:] + extra), axis=1)


def geometric_cost(a, b, metric, buffer_ratio=.10):
    a = np.asarray(a, dtype=float).reshape(-1, 4)
    b = np.asarray(b, dtype=float).reshape(-1, 4)
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    if metric == "iou":
        return iou_distance(list(a), list(b), is_obb=False)
    if metric == "biou":
        return iou_distance(list(buffered_boxes(a, buffer_ratio)),
                            list(buffered_boxes(b, buffer_ratio)), is_obb=False)
    if metric in ("diou", "ciou"):
        score = 2 * AssociationFunction.diou_batch(a, b) - 1
        if metric == "ciou":
            iou = 1 - iou_distance(list(a), list(b), is_obb=False)
            wh_a, wh_b = a[:, 2:]-a[:, :2], b[:, 2:]-b[:, :2]
            v = 4/np.pi**2 * (np.arctan(wh_a[:, 0]/wh_a[:, 1])[:, None]
                                - np.arctan(wh_b[:, 0]/wh_b[:, 1])[None])**2
            # CIoU subtracts alpha*v. Upstream ciou_batch currently adds it.
            score -= v**2 / np.maximum(1-iou+v, 1e-12)
    elif metric == "giou":
        score = 2 * AssociationFunction.giou_batch(a, b) - 1
    elif metric == "fgcd":
        from chart._vendor.gcd_patch import _gcd_batch, _focaler_remap
        score = .5 * (1-iou_distance(list(a), list(b), is_obb=False))
        score += .5 * _focaler_remap(_gcd_batch(a, b), .30, .85)
    else:
        raise ValueError(f"Unknown geometric metric: {metric}")
    # Negative similarities cannot pass either unchanged ByteTrack threshold.
    # Do not map [-1,1] to [0,1], which would implicitly loosen both thresholds.
    return 1 - np.clip(score, 0, 1)


class StagewiseByteTrack(ByteTrack):
    supports_obb = False

    def __init__(self, stage=None, **kwargs):
        super().__init__(**kwargs)
        self.stage = stage or StageConfig()
        self.noise_cfg = AMEMConfig(
            enable_cian=self.stage.cian, enable_ste=False,
            beta_R=64., r_min=.001, q_min=.125, small_q_damp=1.)
        self.batch_kf = AdaptiveKF(self.noise_cfg)
        self.stage_counts = {key: 0 for key in (
            "first_matches", "second_matches", "reactivations")}

    def _predict(self, tracks):
        if not tracks:
            return
        means = np.asarray([t.mean.copy() for t in tracks])
        covs = np.asarray([t.covariance for t in tracks])
        for i, track in enumerate(tracks):
            if track.state != TrackState.Tracked:
                means[i, 7] = 0
        self.batch_kf.q_scales = apply_small_target(
            q_scale_from_consistency(np.array([t.consistency for t in tracks]), self.noise_cfg),
            means[:, 3], self.noise_cfg)
        means, covs = self.batch_kf.multi_predict(means, covs)
        for track, mean, cov in zip(tracks, means, covs):
            track.mean, track.covariance = mean, cov

    def _association_cost(self, tracks, detections, stage):
        raw_cost = iou_distance(tracks, detections, is_obb=False)
        if not tracks or not detections:
            return raw_cost
        active = self.stage.first if stage == "first" else self.stage.second
        cost = raw_cost.copy()
        if active:
            metric = self.stage.first_metric if stage == "first" else self.stage.second_metric
            cost = geometric_cost([t.xyxy for t in tracks], [d.xyxy for d in detections],
                                  metric, self.stage.buffer_ratio)
        if stage == "first":
            cost = fuse_score(cost, detections)
        return cost

    def _update_impl(self, dets, img=None, embs=None):
        self.check_inputs(dets, img)
        if self.is_obb:
            raise ValueError("This experiment supports axis-aligned boxes only")
        dets = self.detection_layout.with_detection_indices(dets)
        self.frame_count += 1
        activated, refound, lost, removed = [], [], [], []
        conf = self.detection_layout.confidences(dets)
        high = dets[conf > self.track_thresh]
        low = dets[(conf > self.min_conf) & (conf < self.track_thresh)]
        make = lambda values: [ObservedSTrack(d, self.max_obs, self.noise_cfg) for d in values]
        detections = make(high)
        unconfirmed = [t for t in self.active_tracks if not t.is_activated]
        tracked = [t for t in self.active_tracks if t.is_activated]
        pool = joint_stracks(tracked, self.lost_stracks)
        self._predict(pool)
        cost = self._association_cost(pool, detections, "first")
        matches, unmatched_tracks, unmatched_high = linear_assignment(cost, thresh=self.match_thresh)
        self.stage_counts["first_matches"] += len(matches)
        for it, idet in matches:
            track, det = pool[it], detections[idet]
            if track.state == TrackState.Tracked:
                track.update(det, self.frame_count)
                activated.append(track)
            else:
                track.re_activate(det, self.frame_count, new_id=False)
                refound.append(track)
                self.stage_counts["reactivations"] += 1

        low_detections = make(low)
        remaining = [pool[i] for i in unmatched_tracks if pool[i].state == TrackState.Tracked]
        cost = self._association_cost(remaining, low_detections, "second")
        matches, unmatched_tracks, _ = linear_assignment(cost, thresh=0.5)
        self.stage_counts["second_matches"] += len(matches)
        for it, idet in matches:
            track = remaining[it]
            track.update(low_detections[idet], self.frame_count)
            activated.append(track)
        for it in unmatched_tracks:
            track = remaining[it]
            track.mark_lost()
            lost.append(track)

        # Confirmation and duplicate removal deliberately retain upstream IoU.
        detections = [detections[i] for i in unmatched_high]
        cost = fuse_score(iou_distance(unconfirmed, detections, is_obb=False), detections)
        matches, unmatched_unconfirmed, unmatched_high = linear_assignment(cost, thresh=0.7)
        for it, idet in matches:
            unconfirmed[it].update(detections[idet], self.frame_count)
            activated.append(unconfirmed[it])
        for it in unmatched_unconfirmed:
            track = unconfirmed[it]
            track.mark_removed()
            removed.append(track)
        for idet in unmatched_high:
            track = detections[idet]
            if track.conf < self.det_thresh:
                continue
            track.activate(self.kalman_filter, self.frame_count)
            activated.append(track)
        for track in self.lost_stracks:
            if self.frame_count - track.end_frame > self.max_time_lost:
                track.mark_removed()
                removed.append(track)
        self.active_tracks = [t for t in self.active_tracks if t.state == TrackState.Tracked]
        self.active_tracks = joint_stracks(self.active_tracks, activated)
        self.active_tracks = joint_stracks(self.active_tracks, refound)
        self.lost_stracks = sub_stracks(self.lost_stracks, self.active_tracks)
        self.lost_stracks.extend(lost)
        self.lost_stracks = sub_stracks(self.lost_stracks, self.removed_stracks)
        self.removed_stracks.extend(removed)
        self.active_tracks, self.lost_stracks = remove_duplicate_stracks(self.active_tracks, self.lost_stracks)
        outputs = [[*t.xyxy, t.id, t.conf, t.cls, t.det_ind]
                   for t in self.active_tracks if t.is_activated]
        return np.asarray(outputs, dtype=np.float32) if outputs else self.empty_output(dtype=np.float32)
