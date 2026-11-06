# NAHCTrack

**面向路侧车辆的噪声自适应与历史校准跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [方法](docs/method.md) · [检测器](docs/detectors.md) · [剪枝](docs/pruning.md) · [RoundaboutHD 复现](docs/roundabout_reproduction.md) · [实验结果](docs/results.md) · [API](docs/api.md)

NAHCTrack 在 ByteTrack 上结合 **CIAN** 与 **HC-IoU**：前者自适应调整卡尔曼过程噪声和观测噪声，后者利用已接受的检测框历史校准关联。跟踪器不需要外观网络或额外训练的跟踪权重。

**复现 RoundaboutHD 对比：**[复现指南](docs/roundabout_reproduction.md)提供原始 12.3M CDFF-DETR 模型、实验所用的 7,200 帧子集、标注与检测缓存，以及复现 ByteTrack 和 NAHCTrack 两行结果的命令。

## 方法概览

<a href="assets/overview.png"><img src="assets/overview.png" alt="检测器剪枝与微调、NAHCTrack 跟踪及 Jetson 边缘部署整体框架" width="100%"></a>

整体流程由**检测器剪枝与微调、NAHCTrack 跟踪、边缘计算部署**三部分组成。CIAN 根据最近一次匹配的新息调整预测协方差，根据当前检测置信度调整观测协方差；HC-IoU 利用运动对齐后的历史框修正高置信度配对、恢复丢失轨迹，并通过低置信度检测续接未匹配轨迹。部署端结合 TensorRT FP16 与 CPU/GPU 帧间并行调度。

图件沿用最新论文的字体、配色和标注。公式及实现对应关系见[方法说明](docs/method.md)。

## 主要结果

<a href="assets/comparison.png"><img src="assets/comparison.png" alt="26 种跟踪配置在四种数据集与检测器设置下的 IDSW、HOTA、IDF1 对比" width="100%"></a>

红色空心星表示 NAHCTrack，空心符号表示未使用 ReID，实心符号表示使用 ReID，虚线箭头由 ByteTrack 指向 NAHCTrack。两行依次为 UA-DETRAC 和 RoundaboutHD，两列依次为原始与剪枝 CDFF-DETR。阴影区域表示 IDSW 不低于、HOTA 和 IDF1 不高于 NAHCTrack 的范围。相较配套 ByteTrack 基线，四种设置的 HOTA 提高 5.82–9.00 个百分点，IDSW 合计从 204 降至 138。

## 主要评测表

两表保留论文中的全部 26 种跟踪配置和两套检测器设置。NAHCTrack 与配套 ByteTrack 基线使用相同的检测输入。

### UA-DETRAC

每格依次为 **原始／剪枝 CDFF-DETR**。† 表示使用 ReID。

| 跟踪器 | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | 耗时 ms/帧 ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| SORT | 77.20 / 77.70 | 75.82 / 76.34 | 91.78 / 91.52 | 91.29 / 91.28 | 28 / 24 | 1.41 / 1.22 |
| **ByteTrack** | 74.59 / 77.01 | 74.85 / 77.86 | 83.78 / 85.97 | 90.77 / 93.10 | 5 / 2 | 2.11 / 1.95 |
| OC-SORT | **82.06** / 82.54 | **81.96** / 82.34 | **92.17** / **92.04** | **94.65** / 94.60 | 6 / 3 | 2.10 / 2.17 |
| MotionTrack | 76.24 / 79.20 | 74.65 / 77.90 | 86.29 / 88.93 | 88.87 / 90.61 | 5 / 1 | 2.62 / 2.19 |
| Hybrid-SORT | 78.77 / 80.86 | 79.63 / 80.83 | 86.44 / 89.49 | 92.99 / 93.52 | 11 / 3 | 2.82 / 2.77 |
| SFSORT | 79.58 / 80.91 | 79.03 / 79.63 | 89.42 / 91.33 | 92.38 / 92.18 | 16 / 20 | **0.90** / **0.76** |
| BoostTrack | 74.16 / 78.37 | 75.24 / 78.30 | 80.64 / 87.95 | 88.67 / 92.51 | 29 / 13 | 2.39 / 2.55 |
| COTracker | 73.05 / 74.42 | 73.67 / 75.12 | 86.64 / 87.77 | 92.11 / 93.02 | 2 / 5 | **0.90** / 0.86 |
| SparseTrack | 79.72 / 82.16 | 79.59 / 82.25 | 89.82 / 91.80 | 93.19 / 94.94 | 4 / 3 | 1.53 / 1.47 |
| FastTracker | 75.20 / 76.22 | 75.53 / 76.69 | 85.12 / 85.58 | 91.36 / 91.99 | 3 / 2 | 1.52 / 1.53 |
| SU-T | 79.12 / 80.60 | 79.64 / 80.50 | 87.25 / 89.17 | 93.31 / 93.30 | 4 / 2 | 5.68 / 5.44 |
| TrackSSM | 79.44 / 81.49 | 79.45 / 81.43 | 88.44 / 90.27 | 92.90 / 94.04 | 41 / 49 | 6.82 / 6.67 |
| CHTracker | 80.65 / 81.50 | 80.46 / 80.86 | 90.44 / 91.23 | 93.56 / 93.28 | 15 / 15 | 2.39 / 2.13 |
| Deep SORT † | 74.64 / 75.31 | 73.58 / 74.13 | 86.15 / 86.82 | 89.22 / 89.17 | 34 / 27 | 92.05 / 92.22 |
| BoT-SORT † | 78.99 / 81.14 | 78.94 / 81.20 | 88.69 / 90.42 | 93.05 / 94.39 | 3 / 1 | 97.20 / 98.70 |
| StrongSORT † | 73.67 / 78.07 | 74.72 / 77.05 | 77.86 / 87.03 | 86.64 / 89.74 | 36 / 35 | 99.04 / 100.31 |
| StrongSORT++ † | 73.42 / 78.89 | 74.63 / 78.76 | 77.10 / 86.78 | 86.51 / 90.90 | 23 / 13 | 102.02 / 101.06 |
| Deep OC-SORT † | 81.30 / 82.30 | 80.84 / 82.09 | 91.68 / 91.72 | 93.85 / 94.58 | 17 / 8 | 95.12 / 91.32 |
| ConfTrack † | 76.50 / 78.44 | 76.82 / 78.41 | 90.00 / 91.21 | 94.00 / 94.23 | 19 / 15 | 90.20 / 90.01 |
| Hybrid-SORT + ReID † | 77.97 / 80.11 | 77.30 / 79.00 | 87.47 / 89.92 | 90.91 / 92.03 | 24 / 15 | 101.41 / 92.30 |
| BoostTrack + ReID † | 73.57 / 77.83 | 74.05 / 77.36 | 80.51 / 87.69 | 87.50 / 91.71 | 59 / 31 | 97.53 / 87.46 |
| COTracker + ReID † | 71.71 / 73.61 | 73.08 / 74.79 | 83.10 / 85.57 | 91.87 / 93.02 | 2 / 4 | 94.98 / 76.14 |
| TrackTrack † | 77.58 / 80.09 | 77.87 / 80.09 | 85.60 / 88.42 | 91.92 / 92.91 | **1** / 3 | 97.36 / 90.02 |
| SRITrack † | 75.84 / 77.88 | 71.97 / 73.85 | 89.42 / 91.45 | 85.30 / 86.60 | 32 / 29 | 91.80 / 88.47 |
| CHTracker + ReID † | 80.13 / 81.57 | 79.60 / 80.80 | 90.22 / 91.48 | 92.74 / 93.31 | 16 / 20 | 79.34 / 72.85 |
| **NAHCTrack** | 80.96 / **82.83** | 80.98 / **83.38** | 90.70 / 91.45 | 94.08 / **95.78** | 2 / **0** | 13.14 / 13.22 |
| NAHCTrack − ByteTrack | +6.37 / +5.82 | +6.13 / +5.52 | +6.92 / +5.48 | +3.31 / +2.68 | −3 / −2 | +11.03 / +11.27 |

### RoundaboutHD

每格依次为 **原始／剪枝 CDFF-DETR**。† 表示使用 ReID。

| 跟踪器 | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | 耗时 ms/帧 ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| SORT | 63.81 / 63.77 | 57.05 / 56.32 | 76.71 / 78.36 | 65.63 / 65.18 | 215 / 215 | 2.86 / 2.40 |
| **ByteTrack** | 67.60 / 67.66 | 65.79 / 66.11 | 72.38 / 72.19 | 77.01 / 76.85 | 102 / 95 | 4.36 / 4.15 |
| OC-SORT | 73.20 / 73.67 | 70.39 / 70.52 | 78.06 / 79.64 | 76.09 / 76.78 | 114 / 111 | 4.58 / 4.09 |
| MotionTrack | 72.73 / 72.86 | 69.67 / 69.92 | 77.53 / 77.66 | 80.40 / 79.94 | **55** / **56** | 4.48 / 3.54 |
| Hybrid-SORT | 66.20 / 66.41 | 65.48 / 66.41 | 60.33 / 59.22 | 70.04 / 70.54 | 144 / 145 | 6.02 / 6.29 |
| SFSORT | 70.34 / 70.44 | 65.05 / 65.73 | 77.83 / 77.04 | 72.98 / 72.74 | 155 / 149 | **1.28** / **0.50** |
| BoostTrack | 61.74 / 62.89 | 62.76 / 64.28 | 44.14 / 46.49 | 63.36 / 64.84 | 209 / 188 | 5.23 / 5.32 |
| COTracker | 66.54 / 67.12 | 64.93 / 65.70 | 75.43 / 76.27 | 78.53 / 79.77 | 123 / 138 | 1.57 / 1.52 |
| SparseTrack | 74.87 / 75.75 | 68.97 / 70.66 | **84.30** / **84.44** | 75.87 / 77.32 | 120 / 112 | 3.12 / 2.28 |
| FastTracker | 69.01 / 68.47 | 67.21 / 66.47 | 74.98 / 74.21 | 78.34 / 77.44 | 79 / 87 | 2.69 / 2.36 |
| SU-T | 69.50 / 70.07 | 68.60 / 69.08 | 68.30 / 69.62 | 75.43 / 76.08 | 88 / 94 | 14.03 / 12.71 |
| TrackSSM | 76.40 / 75.67 | 73.33 / 73.10 | 83.26 / 81.61 | 79.50 / 78.74 | 160 / 174 | 8.12 / 7.40 |
| CHTracker | 71.41 / 72.33 | 65.67 / 67.06 | 81.23 / 81.74 | 72.61 / 74.00 | 170 / 153 | 4.65 / 4.72 |
| Deep SORT † | 66.53 / 66.52 | 63.29 / 62.52 | 73.45 / 75.28 | 71.48 / 71.12 | 180 / 183 | 223.49 / 235.31 |
| BoT-SORT † | 72.83 / 73.18 | 72.51 / 72.55 | 71.25 / 72.58 | 77.46 / 77.84 | 88 / 78 | 268.72 / 284.45 |
| StrongSORT † | 61.08 / 61.66 | 63.99 / 63.98 | 37.43 / 40.50 | 62.38 / 62.79 | 230 / 227 | 288.23 / 276.37 |
| StrongSORT++ † | 59.94 / 60.53 | 63.10 / 63.14 | 33.30 / 36.65 | 61.83 / 62.82 | 206 / 196 | 301.83 / 293.03 |
| Deep OC-SORT † | 70.24 / 70.93 | 68.65 / 69.10 | 70.90 / 72.71 | 73.57 / 74.14 | 134 / 147 | 226.21 / 224.49 |
| ConfTrack † | 66.91 / 66.63 | 62.28 / 61.92 | 74.62 / 74.31 | 70.99 / 70.47 | 198 / 212 | 197.78 / 202.61 |
| Hybrid-SORT + ReID † | 70.01 / 69.89 | 71.79 / 71.12 | 63.33 / 63.91 | 76.94 / 75.86 | 155 / 169 | 240.44 / 240.19 |
| BoostTrack + ReID † | 61.74 / 62.77 | 63.23 / 64.16 | 43.23 / 45.96 | 63.54 / 64.73 | 248 / 222 | 231.86 / 227.20 |
| COTracker + ReID † | 64.49 / 64.89 | 63.55 / 64.63 | 69.79 / 69.30 | 77.41 / 78.12 | 85 / 85 | 209.45 / 212.63 |
| TrackTrack † | 71.45 / 71.79 | 66.46 / 66.89 | 79.00 / 79.47 | 75.72 / 75.96 | 114 / 102 | 226.89 / 227.12 |
| SRITrack † | 70.09 / 69.19 | 66.09 / 64.89 | 75.64 / 75.21 | 75.86 / 74.71 | 129 / 129 | 244.79 / 252.76 |
| CHTracker + ReID † | 71.37 / 72.25 | 65.62 / 66.92 | 81.20 / 81.74 | 72.60 / 73.86 | 173 / 155 | 217.41 / 211.17 |
| **NAHCTrack** | **76.60** / **76.46** | **75.82** / **75.69** | 79.91 / 79.83 | **82.89** / **82.41** | 67 / 69 | 36.26 / 36.13 |
| NAHCTrack − ByteTrack | +9.00 / +8.80 | +10.03 / +9.58 | +7.53 / +7.64 | +5.88 / +5.56 | −35 / −26 | +31.90 / +31.98 |

精度指标为 %，IDSW 为次数，耗时为 ms/帧。粗体数值表示同一检测器下该指标最优（含并列）；末行为 NAHCTrack 相对 ByteTrack 的差值。跟踪耗时不含检测、解码与显示，包含方法使用的 ReID；StrongSORT++ 包含离线处理。每个数据集四个视角的百分比指标等权平均，IDSW 累加。完整数值与评测口径见 [CSV](results/tracker_comparison.csv) 和[评测说明](docs/evaluation.md)。

[完整结果说明](docs/results.md)还提供模块消融与参数敏感性实验。这些视角也用于参数开发。

## 数据集

实验使用两个公开数据集的子集。RoundaboutHD 的实验子集通过 [Release 附件](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1)提供，包含原始 JPEG 帧、标注、帧号映射和检测缓存，并保留源数据集的 MIT 许可与作者归属。UA-DETRAC 数据请从原始发布方获取，本仓库不重新分发。

<a href="assets/datasets.png"><img src="assets/datasets.png" alt="UA-DETRAC 四个片段与 RoundaboutHD 四个机位的真值车辆示例" width="100%"></a>

上排从左到右为 MVI_39851、MVI_40131、MVI_40992、MVI_63553；下排为 cam01–cam04。黄框标出真值车辆，插图放大小目标。

| 数据集与来源 | 使用范围 | 处理方式 |
|:--|:--|:--|
| [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) | MVI_39851、MVI_40131、MVI_40992、MVI_63553 四个片段，共 6,630 帧 | 评测 car 类，保留遮挡和截断目标，不丢弃无目标帧。 |
| [RoundaboutHD](https://github.com/siri-rouser/RoundaboutHD) · [数据下载](https://doi.org/10.15125/BATH-01574) | 四个机位各取原始零基帧号 7200–8999，重新编号，共 7,200 帧 | **仅在评测阶段**进行停车区域过滤，并保护有效真值对应的匹配；在线跟踪仍使用完整检测输入。 |

检测输入统一直接缩放至 640 × 640，预测框再映射回原图分辨率。停车区域的具体规则与指标汇总方法见[评测说明](docs/evaluation.md)。

## 可视化对比

三组图均保留 **ByteTrack（上行）与 NAHCTrack（下行）**，每行八幅图，面板尺寸统一。左侧四列为 UA-DETRAC／原始 CDFF-DETR，右侧四列为 RoundaboutHD／剪枝 CDFF-DETR。点击图片可查看完整分辨率的标注。

### 遮挡前后的身份保持

<a href="assets/qualitative-identity.png"><img src="assets/qualitative-identity.png" alt="两行八列遮挡前后身份保持对比" width="100%"></a>

MVI_40992 的四个时刻中，ByteTrack 的 ID 为 **6 → 5 → 6 → 6**，NAHCTrack 始终保持 ID 6。cam03 中，ByteTrack 为 **91 → 91 → 未匹配 → 101**，NAHCTrack 始终保持 ID 63。青色框表示与本行首个展示帧的 ID 一致，红色框表示 ID 变化，黄色虚线框标出未匹配目标的真值位置。

### 轨迹连续性

<a href="assets/qualitative-continuity.png"><img src="assets/qualitative-continuity.png" alt="八个车辆区间的 ByteTrack 与 NAHCTrack 匹配覆盖对比" width="100%"></a>

每列展示一辆车在选定可见区间内的跟踪情况，列标题标出最终展示帧。NAHCTrack 在七个案例中**多匹配 11–20 帧**，MVI_39851 的两种方法均为 115/116 帧；cam02 从 **262/280 帧提高至 280/280 帧**。蓝色轨迹只连接相邻帧中同一预测 ID 的匹配位置，因此漏匹配形成的断点仍被保留。

### 漏匹配的空间分布

<a href="assets/qualitative-missmaps.png"><img src="assets/qualitative-missmaps.png" alt="八个序列窗口的 ByteTrack 与 NAHCTrack 空间漏匹配率对比" width="100%"></a>

各列的序列与统计窗口标于图上方。黄色至红色表示 32 × 18 网格内由低到高的漏匹配率，真值观测不足 5 次的单元不着色；FN／GT 统计整个窗口的观测次数。四个展示窗口合计，UA-DETRAC 的漏匹配从 **502 次降至 228 次**，RoundaboutHD 从 **456 次降至 331 次**。MVI_63521 是额外的定性分析片段，不属于主评测表所用的四个 UA-DETRAC 序列。

## 安装

使用 Python 3.10 或更高版本：

```bash
git clone --depth 1 https://github.com/judezhu408/NAHCTrack.git
cd NAHCTrack
python -m pip install -e .
python -m nahctrack demo --output runs/demo
```

合成示例无需检测器即可运行。测试环境和实验设置见[复现说明](docs/reproducibility.md)。

## 跟踪

```python
import numpy as np
from nahctrack import NAHCTrack

tracker = NAHCTrack(frame_rate=25)
# 原图像素坐标：x1, y1, x2, y2, confidence, class_id。
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# 输出：x1, y1, x2, y2, track_id, confidence, class_id, detection_index。
```

每帧调用一次 `update`，空检测帧也需要调用。关联前筛选目标类别，切换视频时重置跟踪器。配套 `ByteTrack` 基线与八种消融配置使用同一接口，详见 [API](docs/api.md)。

从 CSV 检测结果运行：

```bash
python -m nahctrack track --detections examples/detections.csv --output runs/tracks.txt --height 540 --width 960 --frame-rate 30 --num-frames 180
```

## CDFF-DETR 检测器

提供 **RoundaboutHD 原始 CDFF-DETR 检测器（12,310,280 参数）**的 [FP32 ONNX 模型](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx)，包含训练权重与推理计算图，输入为 640 × 640、batch size 为 1。UA-DETRAC 检测权重和剪枝权重不提供。

将模型下载至 `weights/`，即可运行：

```bash
python -m pip install -e ".[detector]"
python examples/track_video.py --weights weights/cdff_detr_roundhd.onnx --dataset roundhd --source input.mp4 --frame-rate 15 --output runs/tracks.txt
```

按 [RoundaboutHD 复现指南](docs/roundabout_reproduction.md)下载实验子集，即可使用论文评测协议运行两种跟踪器。预处理、类别与运行后端见[检测器说明](docs/detectors.md)。其他检测器也可以通过检测数组或 CSV 文件接入同一跟踪接口。

## LAMP + DepGraph 剪枝

[LAMP](https://openreview.net/forum?id=H6ATjJ0TKdf) 提供层自适应的重要性评分，[DepGraph](https://openaccess.thecvf.com/content/CVPR2023/html/Fang_DepGraph_Towards_Any_Structural_Pruning_CVPR_2023_paper.html) 协调存在依赖关系的层进行结构化剪枝。仓库提供基于 [Torch-Pruning](https://github.com/VainF/Torch-Pruning) 的[通用 PyTorch 示例](examples/prune_lamp_depgraph.py)，演示两者的组合。

```bash
python -m pip install -e ".[pruning]"
python examples/prune_lamp_depgraph.py
```

[剪枝说明](docs/pruning.md)介绍方法并给出原始论文链接。示例采用小型残差网络，不包含 CDFF-DETR 的层选择或具体剪枝方案，也不提供剪枝后的检测器权重。

## 开发与引用

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

代码配套 NAHCTrack 论文，正式出版信息与论文链接将在可用后补充。引用本实现时，请使用 **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking**。

实现基于 [ByteTrack](https://github.com/FoundationVision/ByteTrack) 与 [BoxMOT](https://github.com/mikel-brostrom/boxmot)，采用 [AGPL-3.0](LICENSE) 许可证，保留的上游许可见[第三方声明](THIRD_PARTY_NOTICES.md)。旧 `chart` 导入与 `chart-mot` 命令继续兼容。
