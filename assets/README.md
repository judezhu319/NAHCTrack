# Paper figures

These assets follow the November 2026 NAHCTrack manuscript. The overview and dataset figures retain the supplied paper's artwork and labels. The comparison is arranged as two rows for the README using the same measurements, symbols and projection geometry. Qualitative figures retain the actual ByteTrack and NAHCTrack rows.

| File | Content |
|:--|:--|
| `overview.png` | Three-stage pipeline: detector compression and fine-tuning, NAHCTrack association, and edge deployment. |
| `comparison.png` | 104 measured points: 26 configurations in four IDSW–HOTA–IDF1 panels. Hollow markers omit ReID; filled markers use it. |
| `datasets.png` | Four UA-DETRAC sequences and four RoundaboutHD views, with ground-truth boxes and small-object insets. |
| `qualitative-identity.png` | Four moments in MVI_40992 and four moments in cam03. |
| `qualitative-continuity.png` | Eight selected vehicle intervals, one per main evaluation sequence. |
| `qualitative-missmaps.png` | Eight sequence windows; MVI_63521 is an additional qualitative case outside the main UA-DETRAC subset. |

Each qualitative figure has eight columns and two rows of equally sized panels: ByteTrack above NAHCTrack. The left four columns use original CDFF-DETR on UA-DETRAC; the right four use pruned CDFF-DETR on RoundaboutHD. Scene pixels, IDs, boxes, trajectories, heatmaps and counters are retained from the paper. Click the README figures for full-resolution views.

Road-scene excerpts come from [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) and [RoundaboutHD](https://researchdata.bath.ac.uk/1574/); dataset rights remain with their providers. The exact evaluated RoundaboutHD subset and original RoundaboutHD detector are provided separately through [GitHub Releases](https://github.com/judezhu408/NAHCTrack/releases). The [reproduction guide](../docs/roundabout_reproduction.md) explains the files and terms. UA-DETRAC data and pruned detector weights are not distributed.

See the [method](../docs/method.md), [results](../docs/results.md), [evaluation protocol](../docs/evaluation.md), and [numeric comparison CSV](../results/tracker_comparison.csv).
