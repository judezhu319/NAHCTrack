<div align="center">

<img src="assets/banner.svg" alt="NAHCTrack：噪声自适应与历史校准跟踪" width="100%">

**面向路侧车辆、无需外观网络的多目标跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [快速开始](#快速开始) · [方法](docs/method.md) · [实验结果](#实验结果) · [补充实验](docs/supplementary.md) · [API](docs/api.md)

</div>

<p align="center"><sub>2026 年 11 月 1 日 Sensors 稿 · Python 包 0.3.0 · AGPL-3.0</sub></p>

**NAHCTrack（Noise-Adaptive and History-Calibrated Tracking）** 在 ByteTrack 上结合噪声自适应卡尔曼估计 **CIAN** 与历史校准关联 **HC-IoU**，利用检测置信度和已接受的观测历史维持车辆身份，不需要外观网络或额外的跟踪器权重。0.3.0 采用 Sensors 稿的最终参数：强化置信度对观测噪声的调节，将历史容量设为 16，并取消小目标阻尼。旧 CHART 接口继续可用。

<img src="assets/overview.zh-CN.png" alt="NAHCTrack 完整流程：CIAN 预测、高低置信度历史关联、状态更新与轨迹管理" width="100%">

| 组成 | 作用 |
|:--|:--|
| **CIAN** | 用上一次有效匹配的新息调整过程噪声，用当前检测置信度调整观测噪声。 |
| **高置信度 HC-IoU** | 通过运动补偿后的历史重叠修正身份归属，并分两轮恢复剩余丢失轨迹。 |
| **低置信度 HC-IoU** | 用轨迹自身校准的历史区间筛选弱检测，减少缺乏历史支持的续接。 |
| **边缘部署** | 将下一帧的 GPU 检测与当前帧的 CPU 跟踪、显示重叠执行，分别报告吞吐率和延迟。 |

仓库包含跟踪代码、配套 ByteTrack 基线、测试、聚合实验结果与论文选图。**不分发检测器权重、导出模型、原始视频、私有检测缓存或完整部署应用。** 检测器只需按接口提供检测框即可。

## 快速开始

使用 Python 3.10 或更高版本，克隆仓库后安装：

```bash
git clone https://github.com/judezhu408/NAHCTrack.git
cd NAHCTrack
python -m pip install -e .
python -m nahctrack demo --output runs/demo
```

生成合成动画示例：

```bash
python -m pip install -e ".[demo]"
python -m nahctrack demo --output runs/demo --gif
```

<p align="center"><img src="assets/synthetic_demo.gif" alt="合成检测输入与 NAHCTrack 身份输出示例" width="780"><br><sub>此动画展示输入输出流程，不作为真实交通数据的精度证据。</sub></p>

### 接入自己的检测器

```python
import numpy as np
from nahctrack import NAHCTrack

tracker = NAHCTrack(frame_rate=30)
# 原图像素坐标：x1, y1, x2, y2, confidence, class_id。
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# 输出：x1, y1, x2, y2, track_id, confidence, class_id, detection_index。
```

每帧都调用 `update`，空检测帧也要调用；新视频开始时调用 `reset()`。关联不区分类别，需要时先筛选目标类别。坐标转换和轨迹生命周期见 [API 文档](docs/api.md)。

```bash
python -m nahctrack track --detections examples/detections.csv --output runs/tracks.txt --height 540 --width 960 --frame-rate 30 --num-frames 180
```

输入 CSV 表头为 `frame,x1,y1,x2,y2,score,class_id`，帧号从 1 开始。旧的 `from chart import CHART`、`python -m chart` 和 `chart-mot` 继续可用。安装包名保留为 `chart-mot`，当前按源码安装。

## 实验结果

Sensors 稿比较了 **22 种跟踪配置、2 个检测器、2 套数据集**。主表使用 UA-DETRAC 的 4 个序列和 RoundaboutHD 的 4 个机位；RoundaboutHD 各方法采用统一的停车区域评价规则。下表为 **ByteTrack → NAHCTrack**。

| 数据集 | 检测器 | HOTA ↑ | AssA ↑ | IDF1 ↑ | 身份切换 ↓ |
|:--|:--|--:|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 74.59 → **80.96** | 74.85 → **80.98** | 90.77 → **94.08** | 5 → **2** |
| UA-DETRAC | 剪枝 CDFF-DETR | 77.01 → **82.83** | 77.86 → **83.38** | 93.10 → **95.78** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 67.60 → **76.60** | 65.79 → **75.82** | 77.01 → **82.89** | 102 → **67** |
| RoundaboutHD | 剪枝 CDFF-DETR | 67.66 → **76.46** | 66.11 → **75.69** | 76.85 → **82.41** | 95 → **69** |

百分比指标对 4 个序列等权平均，IDSW 求和。NAHCTrack 的身份切换合计由 **204 次降至 138 次，减少 32.4%**，四组 IDSW 均位列前二；在 UA-DETRAC 剪枝检测器及 RoundaboutHD 两种检测器下，HOTA、AssA 与 IDF1 均最优。RoundaboutHD 上，MotionTrack 的 IDSW 更低，SparseTrack 和 TrackSSM 的 MOTA 更高。所选视角也用于参数开发。

<img src="assets/comparison.zh-CN.png" alt="22 种配置的四组 IDSW、HOTA 与 IDF1 三维对比" width="100%">

三轴为 **IDSW、HOTA 与 IDF1**，轴外投影保留真实指标位置；空心与实心表示未使用和使用 ReID，空心红星表示 NAHCTrack。浅红区域表示 IDSW 不少于、HOTA 和 IDF1 不高于本方法的范围。[完整结果](docs/results.md)与 [88 行数据](results/tracker_comparison.csv)包含 SparseTrack、MotionTrack、ConfTrack、TrackSSM、SU-T 和 SRITrack。

### 跟踪耗时

| 设置 | NAHCTrack（ms/帧） |
|:--|--:|
| UA · CDFF-DETR | 13.14 |
| UA · 剪枝 | 13.22 |
| RoundaboutHD · CDFF-DETR | 36.26 |
| RoundaboutHD · 剪枝 | 36.13 |

这里统计跟踪阶段，不含检测推理、解码和显示，**不能直接作为完整系统 FPS**。NAHCTrack 无需 ReID 网络，跟踪耗时较各设置最快的 ReID 配置降低 81.7%–85.4%。[计时协议与硬件](docs/evaluation.md)分别说明当前跟踪计时、归档的完整流水线计时以及嵌入式显示吞吐率。

### 模块与参数实验

[八组合消融](docs/ablation.md)在最终公共参数下比较 CIAN（A）、高置信度 HC-IoU（B）和低置信度 HC-IoU（C）。[八参数敏感性实验](docs/supplementary.md)保留全部 98 个数据集级实测点。默认参数或评价范围不同的历史实验放在[归档目录](results/archive/README.md)。

<details>
<summary><strong>查看 CIAN、HC-IoU 与参数敏感性图</strong></summary>

<img src="assets/cian.zh-CN.png" alt="最终参数下 CIAN 的过程噪声、观测噪声和执行顺序" width="100%">
<img src="assets/history.zh-CN.png" alt="运动补偿历史与高低置信度关联校准" width="100%">
<img src="assets/sensitivity-observation.zh-CN.png" alt="检测分组与状态估计参数的敏感性" width="100%">
<img src="assets/sensitivity-history.zh-CN.png" alt="数据关联与历史校准参数的敏感性" width="100%">

[方法文档](docs/method.md)给出公式与源码对应关系。两个数据集采用同一组参数，各指标的最高点不必相同。

</details>

### 定性可视化

<img src="assets/qualitative-identity.png" alt="八种方法在遮挡前、中、后的身份保持对比" width="100%">

在图示两个遮挡窗口内，NAHCTrack 保持同一身份，分别匹配 **72/73、58/61** 个真值观测。八行图片为各方法使用相同展示帧与裁剪区域。[完整定性分析](docs/qualitative.md)还展示轨迹连续性和空间漏匹配：最长同 ID 连续匹配为 **140、119 帧**，与 TrackSSM 并列；在热图所示区域内，漏匹配较 ByteTrack 分别减少 **38.6%、61.1%**。

## 嵌入式部署

最新稿已在 **Jetson Orin Nano Super** 上测试六种推理配置。输入为 `640 × 640`、批大小为 1 时，TRT FP16 的 UA-DETRAC / RoundaboutHD 检测速率为 **27.41 / 21.53 FPS**；相较 PyTorch FP32，检测耗时减少 **62.2% / 59.5%**，每帧能耗减少 **71.6% / 60.7%**，AP 下降 **0.14 / 1.09 个百分点**。[12 组完整数据](results/jetson_backends.csv)。

<img src="assets/schedule.zh-CN.png" alt="串行与帧间重叠调度：传输、推理、跟踪和显示的计时边界" width="100%">

在同批次、每模式重复三次的 720p 视频回放中，帧间重叠使显示吞吐率由 **11.43 提高至 20.31 FPS**，单帧端到端延迟均值则由 **87.39 增至 98.36 ms**。早期回放结果单独留档。论文另已完成 `640 × 480` 路侧采集、跟踪与显示的实地展示，该展示与定量回放测试分别报告。[设备、计时标准与延迟表](docs/deployment.md)。

[剪枝说明](docs/compression.md)采用六组 AP 复算与检测计时结果：剪枝使 UA-DETRAC、RoundaboutHD 的检测耗时分别减少 15.1%、13.3%。实测记录与论文转录不一致的数值分别保留。上述 Jetson 回放使用早期冻结跟踪参数，尚未按 0.3.0 默认值重新计时。

## 仓库内容

| 位置 | 内容 |
|:--|:--|
| [`src/nahctrack/`](src/nahctrack/) | 新名称下的公开入口 |
| [`src/chart/`](src/chart/) | 共享跟踪实现及旧版兼容入口 |
| [`docs/method.md`](docs/method.md)、[`docs/api.md`](docs/api.md) | 公式、源码说明与接入方式 |
| [`docs/results.md`](docs/results.md)、[`docs/supplementary.md`](docs/supplementary.md) | 22 种配置主表、消融与参数实验 |
| [`docs/reproducibility.md`](docs/reproducibility.md) | 可复现范围、外部输入与运行步骤 |
| [`results/`](results/) | 聚合数据及统计口径 |
| [`tests/`](tests/) | 参考回归、API 与命令行测试 |

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
```

## 论文与致谢

论文题名为《融合噪声自适应与历史校准关联的路侧车辆实时多目标跟踪方法》，方法名为 **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking**。公开论文链接与正式引用信息将在可用时补充。

本实现基于 [ByteTrack](https://github.com/FoundationVision/ByteTrack) 与 [BoxMOT](https://github.com/mikel-brostrom/boxmot) 的代码体系。仓库采用 [AGPL-3.0](LICENSE)，并保留 ByteTrack 的 MIT 许可及其他[第三方声明](THIRD_PARTY_NOTICES.md)。
