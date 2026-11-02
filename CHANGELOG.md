# Changelog

## 0.4.0 — 2026-11-02

- Streamlined the repository around tracking, detector inference, tests and the current experiment data.
- Added optional inference support for compatible local CDFF-DETR ONNX models. Detector weights are not distributed.
- Linked the public dataset sources and documented the evaluated subsets and preprocessing.

## 0.3.0 — 2026-11-02

- Adopted the Sensors manuscript parameters: high-confidence split 0.65, history capacity 16, four self-check samples, competitor support 0.3, observation exponent 64, observation-noise minimum 0.001 and process-noise minimum 0.125. Disabled small-target damping.
- Aligned the included ByteTrack baseline with the neutral A/B/C-off configuration. Legacy CHART entry points use the new defaults.
- Updated the 22-configuration comparison, eight-combination ablation and eight-parameter sensitivity study.

## 0.2.0 — 2026-10-29

- Adopted the NAHCTrack name and added `nahctrack` imports and commands while retaining legacy compatibility.

## 0.1.0

- Initial release of the tracker, matched baseline, detection-file interface and tests.
