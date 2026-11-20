# Paper figures

These figures use the artwork from the final English manuscript. Figure 1 is arranged in two rows for the repository. Figures 9–11 show the ByteTrack and NAHCTrack rows from the paper with their original annotations.

| File | Paper figure | Content |
|:--|:--|:--|
| `overview.png` | 2 | Detector compression and fine-tuning, NAHCTrack association and edge deployment. |
| `comparison.png` | 1 | ID switches, HOTA and IDF1 with the original and pruned CDFF-DETR. The red star marks NAHCTrack. The tables give the UA-DETRAC values for C-TWiX and SUSHI that fall outside the plotted ranges. |
| `datasets.png` | 6 | Annotated frames from MVI_40772, MVI_40131, MVI_40992 and MVI_63553 (top) and cam01–cam04 (bottom). |
| `qualitative-identity.png` | 9 | Four frames per vehicle. NAHCTrack retains ID 6 in MVI_40992 and ID 29 in cam03. |
| `qualitative-continuity.png` | 10 | One vehicle per scene. Each counter gives matched frames divided by annotated frames across that vehicle’s trajectory in the test segment. |
| `qualitative-missmaps.png` | 11 | Missed matches divided by ground-truth boxes in each of 32 × 18 grid cells, accumulated over each complete test segment. Cells with fewer than five ground-truth boxes are left uncolored. |

In Figures 9–11, the four left columns use the original CDFF-DETR on UA-DETRAC. The four right columns use the pruned detector on RoundaboutHD. The paper labels RoundaboutHD test frames as 901–1800. These correspond to zero-based source video frames 8100–8999 and frames 1–900 in the reproduction output.

The road-scene excerpts are from UA-DETRAC and RoundaboutHD. The dataset providers retain their respective rights. See the [RoundaboutHD reproduction guide](../docs/roundabout_reproduction.md) for the dataset download and segment selection. The [tracking comparison CSV](../results/tracker_comparison.csv) contains the results for all configurations in Figure 1.
