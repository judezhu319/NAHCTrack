# Synthetic reference outputs

`sensors_reference_2880_frames.json` contains frozen outputs for the deterministic scenario
in `tests/test_tracking.py`: 180 frames × eight ablations × two frame rates (15 and
30 fps). It contains synthetic boxes and IDs only, with no video, annotations,
detector weights, or private dataset material.

The outputs were captured directly from the experiment factory used for the
2026-10-31 no-damping component study, before updating this package to those
parameters. The reference includes all eight factorial cells, with a common
0.65 high-score threshold, 16-observation history and no size-specific Q damping.
Tests compare every output
value exactly, including posterior coordinates, IDs, scores, classes, and input
detection indices. They check packaging parity, not benchmark accuracy.
