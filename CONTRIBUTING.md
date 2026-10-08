# Contributing

Install the tested numerical dependencies with
`python -m pip install -r configs/requirements-tested.txt`, then install with
`python -m pip install -e ".[dev,demo]"` and run
`python -m pytest -q` before submitting a change. Use synthetic detections for
small reproductions. The tracker accepts detections; it does not load a model.

Keep fixes to packaging or input handling separate from algorithm changes.
The frozen regression fixture checks the reference tracking outputs; do not
regenerate it merely to make a changed implementation pass. New behavior should
have a specific test and an explanation of its effect on the reference setup.

Preserve upstream notices and use the repository's AGPL-3.0 license for
contributions. Never attach private detector weights, personal information,
credentials or raw camera data to an issue or pull request.
