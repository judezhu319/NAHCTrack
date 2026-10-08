"""Causal, confidence-anchored space-time overlap candidates.

Only association costs change. The detector, CIAN filter, thresholds, lifecycle
and emitted posterior boxes are inherited without modification.
"""
from pathlib import Path
from collections import deque
import sys
import numpy as np

from chart._vendor.mass_support import MassSupportTracker, bounded_reference, fixed_area_iou
from chart._vendor.residual_support import protected_recovery
from chart._vendor.differentiated_tracker import DifferentiatedByteTrack, iou_components
from chart._vendor.boxmot.utils.matching import fuse_score, iou_distance
from chart._vendor.boxmot.utils.matching import linear_assignment
from scipy.optimize import linear_sum_assignment
from chart._vendor.boxmot.trackers.bytetrack.basetrack import TrackState


def balanced_reassignment(reference, proposal, threshold):
    """Reassign feasible edges within the reference's matched vertex set."""
    pairs, _, _ = linear_assignment(reference, thresh=threshold)
    result = np.ones_like(reference)
    if not len(pairs):
        return result
    rows, cols = pairs[:, 0], pairs[:, 1]
    ix = np.ix_(rows, cols)
    feasible = reference[ix] <= threshold
    objective = np.where(feasible, proposal[ix], np.inf)
    rr, cc = linear_sum_assignment(objective)
    result[rows[rr], cols[cc]] = reference[rows[rr], cols[cc]]
    return result


def observation_reassignment(reference, proposal, threshold):
    """Keep selected detections; choose their identities among feasible tracks."""
    pairs, _, _ = linear_assignment(reference, thresh=threshold)
    result = np.ones_like(reference)
    if not len(pairs):
        return result
    cols = pairs[:, 1]
    feasible = reference[:, cols] <= threshold
    rows, col_index = linear_sum_assignment(np.where(feasible, proposal[:, cols], np.inf))
    result[rows, cols[col_index]] = reference[rows, cols[col_index]]
    return result


def active_reassignment(reference, proposal, threshold, active):
    """Fix lost-track pairs and reassign selected active-track observations."""
    pairs, _, _ = linear_assignment(reference, thresh=threshold)
    result = np.ones_like(reference)
    if not len(pairs):
        return result
    fixed = pairs[~active[pairs[:, 0]]]
    if len(fixed):
        result[fixed[:, 0], fixed[:, 1]] = reference[fixed[:, 0], fixed[:, 1]]
    cols = pairs[active[pairs[:, 0]], 1]
    if len(cols):
        rows = np.flatnonzero(active)
        ix = np.ix_(rows, cols)
        rr, cc = linear_sum_assignment(np.where(reference[ix] <= threshold, proposal[ix], np.inf))
        result[rows[rr], cols[cc]] = reference[rows[rr], cols[cc]]
    return result


def anchor_model(history, frame):
    """Fit centers and log-extents using the stronger half of recent scores."""
    if len(history) < 4:
        return None
    time = np.array([r[0] for r in history], float)
    boxes = np.array([r[1] for r in history], float)
    score = np.array([r[2] for r in history], float)
    strong = score >= np.median(score)
    if strong.sum() < 3:
        return None
    time, boxes, score = time[strong], boxes[strong], score[strong]
    wh = boxes[:, 2:]-boxes[:, :2]
    state = np.c_[(boxes[:, :2]+boxes[:, 2:])/2, np.log(wh)]
    weights = score**2
    origin = np.average(time, weights=weights)
    center = np.average(state, axis=0, weights=weights)
    dt = time-origin
    velocity = (weights[:,None]*dt[:,None]*(state-center)).sum(axis=0)/(weights*dt**2).sum()
    fitted = center+(time-origin)[:,None]*velocity
    residual = state-fitted
    scale = np.r_[np.median(wh,axis=0), 1., 1.]
    noise = np.sqrt(np.average((residual/scale)**2,axis=0,weights=weights).sum())
    gap = frame-time[-1]
    span = time[-1]-time[0]
    reliability = (len(time)-2)/(len(time)-1)/(1+noise)*min(1., span/max(gap,1))
    target = center+(frame-origin)*velocity
    target[2:] = np.clip(target[2:], np.log(wh.min(axis=0)/2), np.log(wh.max(axis=0)*2))
    half = np.exp(target[2:])/2
    forecast = np.r_[target[:2]-half, target[:2]+half]
    return time, boxes, weights, velocity, reliability, forecast


def tube_components(predicted, detections, history, frame):
    """Transport detections backward and accumulate weighted area overlap."""
    model = anchor_model(history, frame)
    p = np.asarray(predicted,float).reshape(1,4)
    d = np.asarray(detections,float).reshape(-1,4)
    ordinary = iou_components(p,d)[4][0]
    if model is None:
        return ordinary, ordinary, 0.
    time, boxes, weights, velocity, reliability, forecast = model
    weights = weights/weights.sum()
    dc = (d[:,:2]+d[:,2:])/2
    dw = d[:,2:]-d[:,:2]
    inter_total = np.zeros(len(d))
    union_total = np.zeros(len(d))
    for t,b,w in zip(time,boxes,weights):
        dt=frame-t
        center=dc-dt*velocity[:2]
        size=dw*np.exp(np.clip(-dt*velocity[2:],-np.log(2),np.log(2)))
        back=np.c_[center-size/2,center+size/2]
        *_,inter,area_p,area_d=iou_components(b[None],back)
        inter_total += w*inter[0]
        union_total += w*(area_p+area_d-inter)[0]
    temporal=inter_total/np.maximum(union_total,1e-12)
    fitted=iou_components(forecast[None],d)[4][0]
    return temporal, fitted, reliability


def history_overlap_bounds(detections, history, frame):
    """Observed range of overlap after motion-compensating reliable anchors."""
    model=anchor_model(history,frame)
    d=np.asarray(detections,float).reshape(-1,4)
    if model is None:
        return np.zeros(len(d)),np.ones(len(d))
    time,boxes,weights,velocity,reliability,forecast=model
    dc=(d[:,:2]+d[:,2:])/2
    dw=d[:,2:]-d[:,:2]
    values=[]
    for t,b in zip(time,boxes):
        dt=frame-t
        center=dc-dt*velocity[:2]
        size=dw*np.exp(np.clip(-dt*velocity[2:],-np.log(2),np.log(2)))
        back=np.c_[center-size/2,center+size/2]
        values.append(iou_components(b[None],back)[4][0])
    return np.min(values,axis=0),np.max(values,axis=0)


def dominant_reassignment(reference, proposal, threshold, active, lower, upper, supported=None):
    """Require a challenger's historical lower bound to exceed the incumbent's upper bound."""
    pairs,_,_=linear_assignment(reference,thresh=threshold)
    result=np.ones_like(reference)
    if not len(pairs):return result
    cols=pairs[:,1]
    eligible=np.zeros_like(reference,dtype=bool)
    for incumbent,j in pairs:
        eligible[incumbent,j]=True
        if active[incumbent]:
            allowed=active & (lower[:,j]>upper[incumbent,j]) & (reference[:,j]<=threshold)
            if supported is not None:
                allowed &= supported[:,j]
            eligible[:,j] |= allowed
    rows,c=linear_sum_assignment(np.where(eligible[:,cols],proposal[:,cols],np.inf))
    result[rows,cols[c]]=reference[rows,cols[c]]
    return result


def interval_projection(ordinary, lower, upper, exclusive=False):
    """Project current overlap into its motion-compensated historical range."""
    result=np.clip(ordinary,lower,upper)
    if exclusive:
        unique=np.ones_like(ordinary,dtype=bool)
        for i in range(len(ordinary)):
            competitors=np.delete(upper,i,axis=0)
            if len(competitors):
                unique[i]=lower[i]>competitors.max(axis=0)
        result=np.where(unique,result,np.minimum(ordinary,result))
    return result


def certified_low_assignment(reference, temporal, lower, upper, threshold=.5, recover=True):
    """Replace a weak observation only with separated, absolute history support."""
    pairs, _, _ = linear_assignment(reference, thresh=threshold)
    result = np.ones_like(reference)
    exclusive = np.ones_like(reference, dtype=bool)
    for i in range(len(reference)):
        rivals = np.delete(upper, i, axis=0)
        if len(rivals):
            exclusive[i] = lower[i] > rivals.max(axis=0)
    supported = (lower >= 1-threshold) & exclusive
    if len(pairs):
        rows = pairs[:, 0]
        eligible = np.zeros_like(reference, dtype=bool)
        for i, incumbent in pairs:
            eligible[i, incumbent] = True
            eligible[i] |= supported[i] & (lower[i] > upper[i, incumbent])
        rr, cc = linear_sum_assignment(np.where(eligible[rows], 1-temporal[rows], np.inf))
        selected_rows = rows[rr]
        original = dict(pairs)
        for i, j in zip(selected_rows, cc):
            result[i, j] = reference[i, j] if original[i] == j else 1-temporal[i, j]
    # Additional continuations use only the still-unmatched rows and columns.
    return protected_recovery(result, 1-temporal, threshold, supported)[0] if recover else result


class TemporalIoUTracker(MassSupportTracker):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.anchors = {}

    def _update_impl(self,dets,img=None,embs=None):
        output=super()._update_impl(dets,img,embs)
        for t in self.active_tracks:
            if t.end_frame == self.frame_count and t.conf > self.track_thresh:
                o=t.observations[-1][1]
                half=np.array([o[2]*o[3],o[3]])/2
                self.anchors.setdefault(t.id,deque(maxlen=24)).append(
                    (self.frame_count,np.r_[o[:2]-half,o[:2]+half],float(t.conf)))
        return output

    def _association_cost(self,tracks,detections,stage):
        mode=self.research.high if stage=='first' else self.research.low
        if mode in ('iou','mass_lost') or not tracks or not detections:
            return super()._association_cost(tracks,detections,stage)
        raw=iou_distance(tracks,detections,is_obb=False)
        ordinary=1-raw
        temporal=[];fitted=[];weight=[]
        boxes=np.array([d.xyxy for d in detections])
        for t in tracks:
            u,v,w=tube_components(t.xyxy,boxes,self.anchors.get(t.id,[]),self.frame_count)
            temporal.append(u);fitted.append(v);weight.append(w)
        temporal=np.array(temporal);fitted=np.array(fitted);weight=np.array(weight)[:,None]
        if mode in ('certified_low','certified_swap'):
            bounds = [history_overlap_bounds(boxes, self.anchors.get(t.id, []), self.frame_count)
                      for t in tracks]
            lower = np.array([b[0] for b in bounds])
            upper = np.array([b[1] for b in bounds])
            return certified_low_assignment(raw, temporal, lower, upper, recover=mode=='certified_low')
        if mode in ('tube','balanced','observation','observation_lost','active_lost','dominant_lost','confirmed_lost','confirmed_supported'):
            similarity=(1-weight)*ordinary+weight*temporal
        elif mode in ('exclusive_tube','aged_exclusive_tube'):
            if mode=='aged_exclusive_tube':
                age=[]
                for t in tracks:
                    model=anchor_model(self.anchors.get(t.id,[]),self.frame_count)
                    if model is None:
                        age.append(0.)
                    else:
                        time=model[0]
                        span=time[-1]-time[0]
                        age.append(span/(span+self.frame_count-time[-1]))
                weight=weight*np.asarray(age)[:,None]
            mutual=(temporal>=temporal.max(axis=0,keepdims=True)) & (temporal>=temporal.max(axis=1,keepdims=True))
            supported=np.where(mutual,temporal,np.minimum(ordinary,temporal))
            similarity=(1-weight)*ordinary+weight*supported
        elif mode=='confidence_tube':
            confidence=np.array([d.conf for d in detections])[None,:]
            uncertain=np.clip((self.track_thresh-confidence)/(self.track_thresh-self.min_conf),0,1)
            w=weight*uncertain
            similarity=(1-w)*ordinary+w*temporal
        elif mode in ('interval','interval_exclusive'):
            bounds=[history_overlap_bounds(boxes,self.anchors.get(t.id,[]),self.frame_count) for t in tracks]
            lower,upper=np.array([b[0] for b in bounds]),np.array([b[1] for b in bounds])
            similarity=interval_projection(ordinary,lower,upper,mode=='interval_exclusive')
        elif mode=='fit':
            similarity=(1-weight)*ordinary+weight*fitted
        elif mode=='guard':
            agreement=np.divide(temporal,np.maximum(temporal,ordinary),out=np.ones_like(temporal),
                                where=np.maximum(temporal,ordinary)>0)
            similarity=ordinary*(1-weight+weight*agreement)
        elif mode=='recover':
            similarity=np.maximum(ordinary,(1-weight)*ordinary+weight*temporal)
            proposal=1-similarity
            reference=raw
            if stage=='first':
                proposal=fuse_score(proposal,detections)
                reference=fuse_score(reference,detections)
            return protected_recovery(reference,proposal,self.match_thresh if stage=='first' else .5,
                                      np.ones(raw.shape,bool))[0]
        else:
            raise ValueError(mode)
        cost=1-np.clip(similarity,0,1)
        if stage=='first':
            cost=fuse_score(cost,detections)
        if mode=='balanced':
            reference=fuse_score(raw,detections) if stage=='first' else raw
            return balanced_reassignment(reference,cost,self.match_thresh if stage=='first' else .5)
        if mode in ('observation','observation_lost','active_lost','dominant_lost','confirmed_lost','confirmed_supported'):
            reference=fuse_score(raw,detections) if stage=='first' else raw
            if mode in ('dominant_lost','confirmed_lost','confirmed_supported'):
                bounds=[history_overlap_bounds(boxes,self.anchors.get(t.id,[]),self.frame_count) for t in tracks]
                lower,upper=np.array([b[0] for b in bounds]),np.array([b[1] for b in bounds])
                active=np.array([t.state==TrackState.Tracked for t in tracks])
                supported=temporal>=.5 if mode in ('confirmed_lost','confirmed_supported') else None
                selected=dominant_reassignment(reference,cost,self.match_thresh,active,lower,upper,supported)
            elif mode=='active_lost':
                active=np.array([t.state==TrackState.Tracked for t in tracks])
                selected=active_reassignment(reference,cost,self.match_thresh,active)
            else:
                selected=observation_reassignment(reference,cost,self.match_thresh if stage=='first' else .5)
            if mode in ('observation_lost','active_lost','dominant_lost','confirmed_lost','confirmed_supported'):
                p=np.array([t.xyxy for t in tracks])
                q=np.array([bounded_reference(self.trusted_observations.get(t.id),self.frame_count,t.xyxy)
                            for t in tracks])
                proposed=fuse_score(1-fixed_area_iou(p,q,boxes),detections)
                eligible=np.broadcast_to(np.array([t.state==TrackState.Lost for t in tracks])[:,None],raw.shape)
                if mode == 'confirmed_supported':
                    eligible=eligible & (temporal>=.5)
                selected=protected_recovery(selected,proposed,self.match_thresh,eligible)[0]
            return selected
        return cost
