# Paper figures

These figures retain the typography, colors, measured results and scene evidence of the accompanying NAHCTrack manuscript. The comparison is arranged as two rows for the README; qualitative figures retain only the ByteTrack and NAHCTrack rows. Both language editions share the same English-labelled figures.

| File | Content |
|:--|:--|
| `overview.png` | NAHCTrack pipeline: confidence threshold 0.65, history capacity 16, no small-target damping. |
| `comparison.png` | All 88 comparison points in four IDSW–HOTA–IDF1 panels, with projections at their actual metric positions. |
| `datasets.png` | Four UA-DETRAC sequences and four RoundaboutHD camera views, with ground-truth boxes and small-object insets. |
| `qualitative-identity.png` | Identity through occlusion: MVI_40992 with original CDFF-DETR and cam03 with pruned CDFF-DETR. |
| `qualitative-continuity.png` | Track continuity: MVI_40131 with original CDFF-DETR and cam01 with pruned CDFF-DETR. |
| `qualitative-missmaps.png` | Spatial miss rates: MVI_63553 and cam02, both with original CDFF-DETR; the right scene is enlarged. |

Each qualitative figure contains two rows and six 16:9 panels. The first row is ByteTrack and the second is NAHCTrack. No new predictions or synthetic scene content were introduced for these layouts.

Road-scene images are illustrative excerpts from [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) and [RoundaboutHD](https://researchdata.bath.ac.uk/1574/). Obtain the full datasets and their terms from the original providers. Model weights, raw videos and full annotation sets are not included.

See the [method](../docs/method.md), [results](../docs/results.md), [evaluation protocol](../docs/evaluation.md), and [numeric comparison CSV](../results/tracker_comparison.csv).
