# Changelog

## 0.5.0 — 2026-11-06

- Updated both README editions with the latest manuscript overview, a two-row 26-configuration results figure, synchronized tables and eight-column ByteTrack/NAHCTrack visualizations.
- Limited the detector release to the original RoundaboutHD 12.3M CDFF-DETR FP32 ONNX model; removed the UA-DETRAC weight download.
- Added the evaluated RoundaboutHD subset as Release assets: 7,200 original JPEG frames, tracking annotations, frame mappings and detection caches.
- Added paired ByteTrack/NAHCTrack reproduction with the paper’s parking-region evaluation protocol, plus cached-detection and fresh-ONNX modes.
- Documented dataset attribution and MIT terms separately from the AGPL-3.0 software license.

## 0.4.1 — 2026-11-02

- Released the two original 12.3M CDFF-DETR models as FP32 ONNX assets, with download and inference instructions.
- Added a generic LAMP + DepGraph pruning example and paper references, without pruned detector weights or a CDFF-DETR-specific pruning recipe.
- Clarified the paper's tracker frame-rate parameters: UA-DETRAC 30 and RoundaboutHD 15.

## 0.4.0 — 2026-11-02

- Streamlined the repository around tracking, detector inference, tests and the current experiment data.
- Added optional inference support for compatible local CDFF-DETR ONNX models; this version required user-supplied weights.
- Linked the public dataset sources and documented the evaluated subsets and preprocessing.

## 0.3.0 — 2026-11-02

- Adopted the Sensors manuscript parameters: high-confidence split 0.65, history capacity 16, four self-check samples, competitor support 0.3, observation exponent 64, observation-noise minimum 0.001 and process-noise minimum 0.125. Disabled small-target damping.
- Aligned the included ByteTrack baseline with the neutral A/B/C-off configuration. Legacy CHART entry points use the new defaults.
- Updated the 22-configuration comparison, eight-combination ablation and eight-parameter sensitivity study.

## 0.2.0 — 2026-10-29

- Adopted the NAHCTrack name and added `nahctrack` imports and commands while retaining legacy compatibility.

## 0.1.0

- Initial release of the tracker, matched baseline, detection-file interface and tests.
