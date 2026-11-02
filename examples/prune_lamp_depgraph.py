"""Generic LAMP + DepGraph demonstration on a small, untrained residual CNN."""

import argparse
import json

import torch
from torch import nn
import torch_pruning as tp


class TinyResidualCNN(nn.Module):
    """A self-contained example with a residual addition and a fixed output size."""

    def __init__(self):
        super().__init__()
        self.stem = nn.Conv2d(3, 16, 3, padding=1, bias=False)
        self.stem_bn = nn.BatchNorm2d(16)
        self.conv1 = nn.Conv2d(16, 16, 3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(16)
        self.conv2 = nn.Conv2d(16, 16, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(16)
        self.projection = nn.Conv2d(16, 16, 1, bias=False)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Linear(16, 4)

    def forward(self, image):
        identity = torch.relu(self.stem_bn(self.stem(image)))
        branch = torch.relu(self.bn1(self.conv1(identity)))
        feature = torch.relu(identity + self.bn2(self.conv2(branch)))
        feature = self.pool(self.projection(feature)).flatten(1)
        return self.classifier(feature)


def prune_model(model, example_inputs, ratio, ignored_layers):
    """Prune a PyTorch model in place using grouped LAMP scores and DepGraph.

    ``ignored_layers`` contains modules whose output dimensions must be retained.
    The caller supplies these constraints for their own architecture.
    """
    if not 0 <= ratio < 1:
        raise ValueError("ratio must be in [0, 1)")
    # DepGraph traces the forward pass through autograd. Keep gradients enabled.
    with torch.enable_grad():
        pruner = tp.pruner.BasePruner(
            model,
            example_inputs,
            importance=tp.importance.LAMPImportance(p=2, group_reduction="mean"),
            global_pruning=True,
            pruning_ratio=ratio,
            ignored_layers=ignored_layers,
            iterative_steps=1,
        )
        pruner.step()
    return model


def describe(model):
    return {
        "parameters": sum(parameter.numel() for parameter in model.parameters()),
        "conv_channels": {
            name: [layer.in_channels, layer.out_channels]
            for name, layer in model.named_modules()
            if isinstance(layer, nn.Conv2d)
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ratio", type=float, default=0.25,
        help="Global channel-pruning fraction for this demonstration (default: 0.25).",
    )
    args = parser.parse_args()
    torch.manual_seed(0)
    torch.set_num_threads(1)
    model = TinyResidualCNN().eval()
    inputs = torch.randn(1, 3, 32, 32)
    before = describe(model)
    # Preserve only this toy classifier's four outputs; DepGraph adjusts its inputs.
    prune_model(model, inputs, args.ratio, ignored_layers=[model.classifier])
    with torch.no_grad():
        output = model(inputs)
    print(json.dumps({"before": before, "after": describe(model),
                      "output_shape": list(output.shape)}, indent=2))


if __name__ == "__main__":
    main()
