# Qualitative comparisons

[README](../README.md) · [Full-sequence results](results.md) · [Evaluation](evaluation.md)

These figures follow the Sensors manuscript: eight methods per row group, with three time points or subwindows for each of two scenes. All methods use the same displayed frames and crops within a scene. Local observation counts complement the full-sequence metrics; they are not substitutes for them.

## Identity preservation through occlusion

<img src="../assets/qualitative-identity.png" alt="Eight methods across two occlusion scenes, with three frames per scene" width="100%">

The left group uses UA-DETRAC MVI_40992 with CDFF-DETR at frames 235, 259 and 280. The right group uses RoundaboutHD cam03 with pruned CDFF-DETR at frames 1185, 1188 and 1200. Green means the predicted ID agrees with the row's reference identity; red indicates a changed ID.

In the UA scene, ByteTrack displays IDs 6 → 5 → 6 and SU-T changes from 6 to 5; NAHCTrack keeps ID 6. In the RoundaboutHD scene, ByteTrack changes from 91 to 101 and SU-T from 66 to 73; NAHCTrack keeps ID 63. Over the complete observation windows, NAHCTrack matches 72/73 and 58/61 GT observations with no local identity change.

## Trajectory continuity

<img src="../assets/qualitative-continuity.png" alt="Eight methods' trajectories and matched identities across two continuity windows" width="100%">

The left scene is UA-DETRAC MVI_40131 with CDFF-DETR, evaluated over frames 1436–1576. The right scene is RoundaboutHD cam01 with pruned CDFF-DETR, over frames 305–424. Blue lines connect predicted box centers only when the same predicted identity matches the target in adjacent frames; gaps are not bridged.

| Scene | Method | Matched GT observations | Longest same-ID continuous run |
|:--|:--|--:|--:|
| UA-DETRAC | ByteTrack | 135/141 | 130 frames |
| UA-DETRAC | NAHCTrack | 140/141 | 140 frames |
| RoundaboutHD | ByteTrack | 108/120 | 104 frames |
| RoundaboutHD | NAHCTrack | 119/120 | 119 frames |

NAHCTrack ties Deep OC-SORT and TrackSSM for the longest run in the UA window, and MotionTrack and TrackSSM in the RoundaboutHD window. The [16-row window table](../results/coverage_windows.csv) retains all eight methods rather than only the highlighted pair.

## Spatial missed matches

<img src="../assets/qualitative-misses.png" alt="FN over GT heatmaps for eight methods in two scenes, divided into three temporal windows" width="100%">

Both scenes use CDFF-DETR. UA-DETRAC MVI_63553 spans frames 601–1200. RoundaboutHD cam02 spans frames 561–1160 and displays the approaching-lane region `0 ≤ x < 2560`, `600 ≤ y < 2040`. Each 600-frame window is divided into three 200-frame subwindows. A 32 × 18 grid over the original image accumulates FN/GT at GT-center locations, with a common yellow-to-red scale from 0% to 100%. Cells with fewer than five observations are uncolored; their observations remain in the annotated totals.

NAHCTrack has 167 misses versus ByteTrack's 272 among 3,600 UA observations, a reduction of 38.6%. In the displayed RoundaboutHD region, it has 72 versus 185 among 1,978 observations, a reduction of 61.1%. SRITrack has fewer misses in these windows (92 and 66). NAHCTrack ranks fourth and third among the eight displayed methods for these local miss counts. The [full window counts](../results/heatmap_windows.csv) record these differences.

The maps describe where observations are missed. They do not measure identity consistency: a tracker can have a lower FN count while assigning more inconsistent identities elsewhere in the sequence.
