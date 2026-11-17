# Paper figures

The assets retain the November 17, 2026 manuscript's artwork and typography. The main comparison is arranged in two rows. The qualitative figures retain the original ByteTrack and NAHCTrack rows, including the scene pixels, boxes, IDs, trajectories, heatmaps and counters.

| File | Content |
|:--|:--|
| `overview.png` | Compression and fine-tuning, NAHCTrack tracking, and edge deployment |
| `comparison.png` | Four IDSW–HOTA–IDF1 panels; UA-DETRAC focuses on the dense range, with out-of-range values retained in the CSV and README tables |
| `datasets.png` | MVI_40772, MVI_40131, MVI_40992, MVI_63553 and cam01–cam04 |
| `qualitative-identity.png` | Four moments each in MVI_40992 and cam03 |
| `qualitative-continuity.png` | Eight vehicles over their annotated intervals within the selected test halves |
| `qualitative-missmaps.png` | Eight complete test halves with original UA-DETRAC and pruned RoundaboutHD detections |

Each qualitative figure has eight columns and two equally sized rows, ByteTrack above NAHCTrack. All three figures use original CDFF-DETR on UA-DETRAC and the pruned detector on RoundaboutHD. Headers preserve the paper's frame numbering. RoundaboutHD figure frames 901–1800 correspond to original zero-based video frames 8100–8999 and reproduction-output frames 1–900.

Road-scene excerpts come from [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) and [RoundaboutHD](https://researchdata.bath.ac.uk/1574/), with rights retained by their providers. The [reproduction guide](../docs/roundabout_reproduction.md) gives data sources and terms. The [numeric comparison CSV](../results/tracker_comparison.csv) contains all displayed configurations.
