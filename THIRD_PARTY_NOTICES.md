# Third-party notices

This release contains a portable subset of BoxMOT's ByteTrack implementation and
the NAHCTrack research extensions. The combined software is distributed under the
GNU Affero General Public License, version 3; see [LICENSE](LICENSE).

| Component | Attribution | Source | License |
|---|---|---|---|
| Vendored tracker infrastructure | Mikel Broström and BoxMOT contributors | [BoxMOT](https://github.com/mikel-brostrom/boxmot) | AGPL-3.0 |
| ByteTrack algorithm and upstream implementation | Yifu Zhang and ByteTrack contributors | [ByteTrack](https://github.com/ifzhang/ByteTrack) | [MIT notice](licenses/ByteTrack-MIT.txt) |
| Kalman filtering and assignment ancestry | Nicolai Wojke and Deep SORT contributors | [Deep SORT](https://github.com/nwojke/deep_sort) | [GPL-3.0 notice](licenses/DeepSORT-GPL-3.0.txt) |

The bundled subset is in `src/chart/_vendor/boxmot`; its AGPL source headers are
preserved. It is a frozen project snapshot derived from BoxMOT 19.0.0, not an
installation of the latest BoxMOT package. The research modules around it add
CIAN filtering and HC-IoU association. NumPy, SciPy, lap and OpenCV remain separate
installed dependencies with their own licenses.

## Changes in this distribution — 9 October 2026

Imports are moved into the private `chart._vendor` namespace. The distribution
adds a detector-independent public API, per-instance identity state, input
validation, CSV replay, synthetic examples and packaging. The numerical tracking
implementation is retained and checked against the frozen reference fixture.
Historical internal helper names remain to avoid a broad algorithm refactor;
they do not enable STE or GCD in the published CHART configuration.

The optional CDFF-DETR inference adapter uses ONNX Runtime. The original
RoundaboutHD inference model is distributed as a Release asset under AGPL-3.0.
It was exported from the project's customized
Ultralytics RT-DETR implementation; see [Ultralytics](https://github.com/ultralytics/ultralytics).
ONNX Runtime is a separately installed dependency under its own license.
UA-DETRAC detector weights, pruned detector weights, UA-DETRAC data and
unpublished manuscript drafts are not distributed.

The optional LAMP + DepGraph example uses the separately installed
[Torch-Pruning](https://github.com/VainF/Torch-Pruning) library (MIT). Its
`LAMPImportance` implements layer-adaptive scoring on dependency groups. The
original LAMP paper studies unstructured pruning; the example uses this library's
group-wise structural adaptation. Paper links and attribution are in the
[pruning guide](docs/pruning.md). No upstream pruning library source is vendored.

## TrackEval metrics

The reproduction example includes the HOTA, CLEAR and Identity metric code
from [TrackEval](https://github.com/JonathonLuiten/TrackEval), copyright
(c) 2020 Jonathon Luiten, under its [MIT license](examples/_trackeval/LICENSE).
The subset in `examples/_trackeval` is used for the RoundaboutHD evaluation;
upstream attribution is retained.

## RoundaboutHD reproduction data

The RoundaboutHD subset in the `roundabout-reproduction-v1` Release is derived
from **Lin, Yuqiang; Lockyer, Sam; Starwit Technologies GmbH (2025),
RoundaboutHD**, University of Bath Research Data Archive,
[doi:10.15125/BATH-01574](https://doi.org/10.15125/BATH-01574).
The [official record](https://researchdata.bath.ac.uk/1574/) assigns the
`RoundaboutHD.zip` data archive an MIT license. This data license is separate
from the AGPL-3.0 license of the tracking code and released detector.

The subset contains the four cameras' original JPEG images for zero-based source
frames 7200–8999, tracking annotations and a mapping to local frames 1–1800.
The package retains source attribution and license information in `DATA_LICENSE.md`. NAHCTrack's
parking-region rules operate during evaluation; they do not alter the images or
remove detections before tracking. Detection caches are model outputs added for
repeatable tracker comparison. See the [reproduction guide](docs/roundabout_reproduction.md).
