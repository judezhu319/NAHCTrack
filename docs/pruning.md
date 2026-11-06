# LAMP + DepGraph structural pruning

LAMP supplies an importance score; DepGraph identifies parameters that must be removed together. The [standalone example](../examples/prune_lamp_depgraph.py) combines Torch-Pruning's `LAMPImportance` with a global `BasePruner` on a small residual CNN.

This release provides the general method and runnable example. It does not include pruned CDFF-DETR weights, CDFF-DETR layer selections, per-layer ratios or a detector-specific pruning recipe. The original detector downloads are described in [Detector inference](detectors.md).

## Run the example

From the repository root, install the optional pruning dependencies and run:

```bash
python -m pip install -e ".[pruning]"
python examples/prune_lamp_depgraph.py --ratio 0.25
```

The example uses CPU, random weights and a synthetic `1 × 3 × 32 × 32` input. It prints parameter counts, convolution input/output widths and the retained four-class output shape. It downloads no weights and saves no model files. The ratio is a demonstration setting, not a CDFF-DETR experimental setting.

Tested with Python 3.10, PyTorch 2.5.1 (CPU) and Torch-Pruning 1.6.1.

## How the combination works

The original [LAMP paper](https://openreview.net/forum?id=H6ATjJ0TKdf) develops layer-adaptive scores for magnitude-based **unstructured** pruning. Here, Torch-Pruning's grouped implementation first combines weight magnitudes for coupled channels and applies LAMP normalization to those scores. Global ranking determines which channel groups to remove. This is the library's structural application of LAMP, rather than the original weight-mask implementation. See the [authors' LAMP code](https://github.com/jaeho-lee/layer-adaptive-sparsity) and [Torch-Pruning's importance implementation](https://github.com/VainF/Torch-Pruning/blob/v1.6.1/torch_pruning/pruner/importance.py).

[DepGraph](https://openaccess.thecvf.com/content/CVPR2023/html/Fang_DepGraph_Towards_Any_Structural_Pruning_CVPR_2023_paper.html) tracks dependencies across operations. Removing channels also adjusts connected normalization layers, residual branches and downstream input dimensions. The example retains the toy classifier's output dimension while allowing its input width to change. See the [official Torch-Pruning documentation](https://github.com/VainF/Torch-Pruning).

To adapt the function to another model, supply a PyTorch `nn.Module`, representative inputs, a channel budget and any output-dimension constraints. Build the graph with autograd enabled. After structural changes, fine-tune and evaluate the model with its training pipeline; measure latency on the target device. A channel-pruning fraction is neither a parameter-reduction percentage nor an FPS guarantee. The released ONNX detectors are inference exports, not PyTorch inputs to this example.

## References

- Jaeho Lee, Sejun Park, Sangwoo Mo, Sungsoo Ahn and Jinwoo Shin. *Layer-Adaptive Sparsity for the Magnitude-Based Pruning*. ICLR, 2021. [Paper](https://openreview.net/forum?id=H6ATjJ0TKdf) · [Official code](https://github.com/jaeho-lee/layer-adaptive-sparsity).
- Gongfan Fang, Xinyin Ma, Mingli Song, Michael Bi Mi and Xinchao Wang. *DepGraph: Towards Any Structural Pruning*. CVPR, 2023, pp. 16091–16101. [Paper](https://openaccess.thecvf.com/content/CVPR2023/html/Fang_DepGraph_Towards_Any_Structural_Pruning_CVPR_2023_paper.html) · [Official code](https://github.com/VainF/Torch-Pruning).

## 中文说明

LAMP 用于给通道组排序，DepGraph 负责同步删除有依赖关系的参数。示例在一个小型残差网络上运行，展示通道数减少后，残差相加、归一化层和后续层仍保持维度一致。使用的是 Torch-Pruning 对 LAMP 的结构化扩展；原始 LAMP 论文研究的是非结构化权重剪枝。

本仓库提供通用方法、可运行示例和原论文链接，不提供 CDFF-DETR 的剪枝权重、具体剪枝层或专用配置。示例中的比例只用于演示，不对应论文实验。已发布的 RoundaboutHD 原始 ONNX 模型用于检测推理，不能直接作为这个 PyTorch 剪枝示例的输入。
