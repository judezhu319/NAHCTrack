"""Structural-pruning checks; optional dependencies are needed to run these."""

import importlib.util
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_pruning")
spec = importlib.util.spec_from_file_location(
    "pruning_example", Path(__file__).parents[1] / "examples/prune_lamp_depgraph.py"
)
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


@pytest.mark.parametrize("ratio", [0.25, 0.5])
def test_pruning_removes_parameters_and_preserves_residual_dependencies(ratio):
    torch.manual_seed(0)
    torch.set_num_threads(1)
    model = example.TinyResidualCNN().eval()
    inputs = torch.randn(2, 3, 32, 32)
    before = example.describe(model)["parameters"]
    example.prune_model(model, inputs, ratio, ignored_layers=[model.classifier])
    assert example.describe(model)["parameters"] < before
    assert model.stem.out_channels == model.conv2.out_channels < 16
    assert model.conv1.in_channels == model.stem_bn.num_features == model.stem.out_channels
    assert model.conv2.in_channels == model.bn1.num_features == model.conv1.out_channels
    assert model.projection.in_channels == model.bn2.num_features == model.conv2.out_channels
    assert model.classifier.in_features == model.projection.out_channels
    with torch.no_grad():
        output = model(inputs)
    assert output.shape == (2, 4)
    assert torch.isfinite(output).all()
