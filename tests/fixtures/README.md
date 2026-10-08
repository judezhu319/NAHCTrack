# Synthetic reference outputs

`reference_720_frames.json` contains frozen outputs for the deterministic scenario
in `tests/test_tracking.py`: 180 frames × two trackers × two frame rates (15 and
30 fps). It contains synthetic boxes and IDs only, with no video, annotations,
detector weights, or private dataset material.

The outputs were captured from the original paper implementation before the
public API and package namespace were introduced. Tests compare every output
value exactly, including posterior coordinates, IDs, scores, classes, and input
detection indices. They check packaging parity, not benchmark accuracy.
