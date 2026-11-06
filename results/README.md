# Experiment data

| File | Rows | Content |
|:--|--:|:--|
| [tracker_comparison.csv](tracker_comparison.csv) | 104 | 26 configurations × four settings; manuscript-rounded accuracy and tracking time |
| [ablation.csv](ablation.csv) | 32 | Eight A/B/C combinations; original-precision accuracy and factorial timing |
| [sensitivity.csv](sensitivity.csv) | 98 | Eight fixed-center parameter sweeps; accuracy only |
| [nahctrack_stages.csv](nahctrack_stages.csv) | 4 | Direct detection/tracking/total stage means for NAHCTrack |
| [new_2026_trackers.csv](new_2026_trackers.csv) | 12 | TrackSSM, SU-T and SRITrack original-precision accuracy and timing means |
| [parking_protocol.json](parking_protocol.json) | — | RoundaboutHD parking polygons and per-frame evaluation rule |

`ua` and `roundhd` identify UA-DETRAC and RoundaboutHD; `cdff` and `prune` identify original and pruned CDFF-DETR. Both settings remain in the experiment tables. The original RoundaboutHD model is available through the [detector guide](../docs/detectors.md), with a [reproduction package](../docs/roundabout_reproduction.md) for the ByteTrack and NAHCTrack rows. UA-DETRAC and pruned weights are not distributed.

Percentage metrics are equally averaged over four views. HOTA/AssA first average 19 localization thresholds within each view; IDSW, FP and FN are summed. `HOTA(0)` is a diagnostic, not the headline HOTA. The [evaluation protocol](../docs/evaluation.md) defines classes, frames, ignore regions and hardware.

`value_status=manuscript_reported_rounded` identifies the main table's display values. Other exports retain saved aggregate precision. The main table's tracker time excludes detection, decoding and display. StrongSORT++ includes amortized offline AFLink/GSI cost and is labeled separately. Adjacent timers in `nahctrack_stages.csv` measure detection + tracking = total, excluding image I/O and rendering.

The ablation's `timing_batch` distinguishes CIAN-enabled no-damping measurements from the other factorial measurements. The current manuscript uses 4.36 ms for ByteTrack with original CDFF-DETR on RoundaboutHD, consistent with the retained factorial measurement. Original-precision values do not imply that all retained decimal digits are experimentally significant.
