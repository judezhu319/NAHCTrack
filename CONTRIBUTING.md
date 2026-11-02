# Contributing

Install with `python -m pip install -e ".[dev]"` and run `python -m pytest -q` before submitting a change. Use small synthetic detections for reproducible bug reports. The tested numerical versions are in `configs/requirements-tested.txt`.

Keep packaging/input fixes separate from algorithm changes. The frozen regression fixture checks reference trajectories; do not regenerate it only to make a changed implementation pass. Explain and test intentional behavior changes.

Preserve the upstream notices and AGPL-3.0 licensing. Do not attach private videos, credentials, personal paths or unreleased model weights to issues or pull requests.
