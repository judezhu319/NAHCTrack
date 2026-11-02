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

The optional CDFF-DETR inference adapter uses ONNX Runtime. The two original
trained inference models are distributed as Release assets under AGPL-3.0.
They were exported from the project's customized
Ultralytics RT-DETR implementation; see [Ultralytics](https://github.com/ultralytics/ultralytics).
ONNX Runtime is a separately installed dependency under its own license.
Pruned detector weights, raw dataset images, videos, ground-truth annotation sets
and unpublished manuscript drafts are not distributed.

The optional LAMP + DepGraph example uses the separately installed
[Torch-Pruning](https://github.com/VainF/Torch-Pruning) library (MIT). Its
`LAMPImportance` implements layer-adaptive scoring on dependency groups. The
original LAMP paper studies unstructured pruning; the example uses this library's
group-wise structural adaptation. Paper links and attribution are in the
[pruning guide](docs/pruning.md). No upstream pruning library source is vendored.
