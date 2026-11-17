# NAHCTrack

**面向路侧车辆的噪声自适应与历史校准跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [方法](docs/method.md) · [检测器](docs/detectors.md) · [剪枝](docs/pruning.md) · [RoundaboutHD 复现](docs/roundabout_reproduction.md) · [实验结果](docs/results.md) · [API](docs/api.md)

NAHCTrack 在 ByteTrack 上引入 **CIAN** 与 **HC-IoU**。CIAN 根据运动新息和检测置信度调整卡尔曼过程噪声与观测噪声，HC-IoU 利用已接纳检测框的历史几何一致性校准关联。跟踪器无需外观网络或额外训练权重。

**复现 RoundaboutHD 对比结果。** [复现指南](docs/roundabout_reproduction.md)提供原始 12.3M CDFF-DETR 模型、标注和检测缓存。当前评测每机位取 **900 帧，共 3,600 帧**，两种跟踪器均从所选半段的首帧清空状态后运行。

[RoundaboutHD 原始检测模型](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) · [RoundaboutHD 数据下载](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1)

## 整体框架

<a href="assets/overview.png"><img src="assets/overview.png" alt="检测器压缩、噪声自适应与历史校准跟踪以及边缘部署整体框架" width="100%"></a>

整体流程包含检测器压缩与微调、NAHCTrack 跟踪和边缘部署。CIAN 利用上次有效匹配的新息调整预测协方差，利用当前检测置信度调整观测协方差。HC-IoU 将候选检测与可信历史对齐，用于高置信度归属修正、丢失恢复与低置信度续接。部署部分采用 TensorRT FP16 与帧间 CPU/GPU 并行调度。[方法说明](docs/method.md)给出公式及实现细节。

## 主要结果

<a href="assets/comparison.png"><img src="assets/comparison.png" alt="23 种配置在四种半段评测设置下的 IDSW、HOTA 与 IDF1 三维对比" width="100%"></a>

红色空心星形表示 NAHCTrack，空心与实心标记分别表示未启用和启用 ReID。虚线箭头由 ByteTrack 指向 NAHCTrack。上、下两排分别为 UA-DETRAC 与 RoundaboutHD，左、右两列分别为原始与剪枝 CDFF-DETR。轴旁标记是同一组指标的投影。UA-DETRAC 面板聚焦结果密集区，范围外的 C-TWiX 与 SUSHI 数值完整列在下方表格中。阴影区域表示 IDSW 不少于 NAHCTrack，且 HOTA、IDF1 均不高于 NAHCTrack 的区域。

相较于 ByteTrack，四种设置的 HOTA 提高 **6.22–8.99 个百分点**，IDF1 提高 **2.93–5.31 个百分点**，IDSW 合计由 **114 次降至 77 次**。NAHCTrack 在 UA-DETRAC 剪枝检测设置下取得最优 HOTA、AssA 和 IDF1，在 RoundaboutHD 原始检测设置下取得最优 AssA 和 IDF1。

## 评测表格

两张表均包含 **22 种对比方法和 NAHCTrack**。每格按 **原始／剪枝 CDFF-DETR** 排列。† 表示启用 ReID，‡ 表示离线序列关联。加粗值为各检测设置下的最优值，并列值均加粗。

### UA-DETRAC

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| **ByteTrack** | 76.25 / 78.45 | 76.81 / 79.50 | 84.61 / 86.89 | 91.62 / 93.52 | 5 / 1 | 2.11 / 1.95 |
| OC-SORT | 83.44 / 84.06 | 83.62 / 84.24 | 92.46 / 92.62 | 95.26 / 95.39 | 6 / 2 | 2.10 / 2.17 |
| MotionTrack | 79.00 / 80.87 | 77.76 / 79.32 | 88.40 / 90.56 | 90.17 / 90.94 | **1** / 1 | 2.62 / 2.19 |
| Hybrid-SORT | 80.72 / 82.88 | 81.66 / 83.17 | 87.97 / 90.85 | 93.09 / 94.64 | 11 / 4 | 2.82 / 2.77 |
| COTracker | 75.41 / 76.89 | 76.39 / 78.17 | 87.45 / 88.40 | 92.98 / 94.06 | 2 / 5 | **0.90** / **0.86** |
| ScoreMOT | 81.21 / 83.29 | 81.38 / 83.47 | 90.07 / 92.16 | 94.19 / 95.29 | 6 / 5 | 1.32 / 1.00 |
| SparseTrack | 81.52 / 84.26 | 81.79 / 84.79 | 90.58 / 92.99 | 94.30 / 96.33 | 4 / 1 | 1.53 / 1.47 |
| C-TWiX | 81.73 / 81.65 | 80.09 / 78.84 | 92.36 / **93.20** | 93.08 / 91.14 | 166 / 122 | 18.09 / 30.81 |
| SORT-PF | 74.47 / 75.29 | 74.28 / 75.71 | 87.22 / 87.35 | 91.39 / 92.81 | 16 / 6 | 458.60 / 394.62 |
| PuTR | 81.93 / 83.53 | 82.49 / 83.72 | 89.95 / 91.83 | 94.93 / 95.16 | 2 / 2 | 263.84 / 130.87 |
| CHTracker | 82.54 / 83.55 | 82.80 / 83.42 | 91.26 / 92.34 | 94.90 / 94.78 | 12 / 10 | 2.39 / 2.13 |
| SU-T | 80.68 / 82.68 | 80.89 / 82.91 | 88.69 / 90.58 | 93.44 / 94.48 | 4 / 2 | 5.68 / 5.44 |
| TrackSSM | 81.54 / 83.81 | 81.73 / 84.28 | 89.91 / 91.75 | 94.09 / 95.72 | 24 / 22 | 6.82 / 6.67 |
| StrongSORT † | 76.87 / 80.86 | 78.86 / 80.42 | 80.07 / 89.21 | 88.43 / 91.96 | 33 / 29 | 99.04 / 100.31 |
| SUSHI † ‡ | 75.82 / 77.06 | 69.69 / 71.38 | 92.81 / 92.96 | 81.67 / 82.56 | 32 / 28 | 93.84 / 91.52 |
| Deep OC-SORT † | **83.64** / 84.24 | **83.68** / 84.58 | **92.93** / 92.63 | 95.20 / 95.84 | 14 / 7 | 95.12 / 91.32 |
| ConfTrack † | 79.25 / 80.77 | 80.12 / 81.04 | 91.48 / 92.45 | **95.54** / 95.32 | 13 / 11 | 90.20 / 90.01 |
| DiffMOT † | 81.92 / 83.73 | 82.29 / 84.06 | 90.29 / 91.93 | 94.47 / 95.69 | 6 / 3 | 102.88 / 101.63 |
| BUSCA † | 76.28 / 78.43 | 77.02 / 79.50 | 84.87 / 86.99 | 91.90 / 93.57 | 3 / **0** | 508.22 / 538.98 |
| CATrack † | 81.34 / 83.32 | 81.92 / 83.79 | 89.28 / 91.12 | 93.58 / 95.31 | 14 / 5 | 83.93 / 63.75 |
| TrackTrack † | 80.31 / 82.11 | 80.94 / 82.30 | 87.75 / 89.92 | 93.77 / 94.14 | **1** / 3 | 97.36 / 90.02 |
| SRITrack † | 79.83 / 81.50 | 77.99 / 79.10 | 90.80 / 92.86 | 89.71 / 90.29 | 8 / 7 | 91.80 / 88.47 |
| **NAHCTrack** | 83.02 / **84.67** | 83.27 / **85.31** | 92.06 / 92.86 | 95.24 / **96.45** | 2 / **0** | 13.14 / 13.22 |
| NAHCTrack − ByteTrack | +6.77 / +6.22 | +6.45 / +5.82 | +7.45 / +5.97 | +3.63 / +2.93 | −3 / −1 | +11.03 / +11.27 |

### RoundaboutHD

| Tracker | HOTA ↑ | AssA ↑ | MOTA ↑ | IDF1 ↑ | IDSW ↓ | ms/frame ↓ |
|:--|--:|--:|--:|--:|--:|--:|
| **ByteTrack** | 68.80 / 68.06 | 67.37 / 67.57 | 74.00 / 70.65 | 79.32 / 77.69 | 58 / 50 | 4.36 / 4.15 |
| OC-SORT | 76.37 / 75.85 | 75.36 / 73.40 | 79.82 / 81.43 | 80.89 / 79.85 | 56 / 62 | 4.58 / 4.09 |
| MotionTrack | 73.06 / 73.53 | 69.61 / 70.86 | 78.06 / 77.81 | 80.97 / 80.89 | **32** / **30** | 4.48 / 3.54 |
| Hybrid-SORT | 68.49 / 68.28 | 69.14 / 69.64 | 62.22 / 59.98 | 73.30 / 72.91 | 76 / 71 | 6.02 / 6.29 |
| COTracker | 67.53 / 68.28 | 66.46 / 68.18 | 76.65 / 76.26 | 81.14 / 82.42 | 62 / 69 | **1.57** / **1.52** |
| ScoreMOT | 75.51 / 74.58 | 73.51 / 73.82 | 78.61 / 74.94 | 80.66 / 79.29 | 54 / 55 | 2.31 / 3.34 |
| SparseTrack | 77.44 / **78.59** | 72.92 / 74.84 | 85.36 / **85.87** | 79.90 / 81.30 | 60 / 55 | 3.12 / 2.28 |
| C-TWiX | 77.39 / 78.17 | 76.50 / **77.36** | 81.09 / 82.09 | 82.82 / **83.33** | 88 / 78 | 29.35 / 21.08 |
| SORT-PF | 69.00 / 69.09 | 68.00 / 67.56 | 73.37 / 74.90 | 76.40 / 77.41 | 73 / 70 | 2707.91 / 2657.91 |
| PuTR | 72.33 / 72.44 | 70.23 / 70.22 | 74.91 / 75.33 | 78.06 / 78.15 | 54 / 56 | 323.63 / 674.34 |
| CHTracker | 74.74 / 75.52 | 70.70 / 72.00 | 82.86 / 83.14 | 78.17 / 79.18 | 86 / 78 | 4.65 / 4.72 |
| SU-T | 70.94 / 71.52 | 70.78 / 71.40 | 69.29 / 70.29 | 77.87 / 78.31 | 51 / 47 | 14.03 / 12.71 |
| TrackSSM | **78.62** / 77.00 | 75.98 / 75.75 | **85.44** / 81.16 | 82.22 / 80.45 | 84 / 87 | 8.12 / 7.40 |
| StrongSORT † | 63.12 / 63.74 | 68.00 / 68.42 | 38.64 / 40.35 | 65.90 / 66.41 | 120 / 107 | 288.23 / 276.37 |
| SUSHI † ‡ | 67.39 / 68.41 | 61.28 / 62.56 | 74.53 / 76.04 | 70.01 / 70.78 | 77 / 79 | 228.27 / 220.37 |
| Deep OC-SORT † | 73.42 / 73.43 | 73.50 / 72.82 | 73.49 / 74.59 | 78.35 / 78.04 | 68 / 81 | 226.21 / 224.49 |
| ConfTrack † | 69.66 / 68.75 | 66.61 / 66.81 | 75.88 / 72.27 | 76.22 / 74.57 | 105 / 111 | 197.78 / 202.61 |
| DiffMOT † | 74.70 / 73.63 | 73.80 / 73.63 | 76.83 / 73.53 | 81.41 / 79.79 | 46 / 45 | 238.73 / 224.40 |
| BUSCA † | 69.05 / 68.51 | 67.80 / 68.56 | 73.99 / 70.57 | 80.02 / 79.09 | 39 / 38 | 158.00 / 134.11 |
| CATrack † | 70.20 / 69.84 | 70.63 / 70.38 | 66.32 / 65.27 | 75.09 / 74.27 | 81 / 78 | 222.63 / 225.64 |
| TrackTrack † | 73.65 / 74.07 | 70.57 / 71.26 | 78.58 / 79.16 | 80.02 / 80.47 | 52 / 46 | 226.89 / 227.12 |
| SRITrack † | 71.58 / 70.09 | 68.02 / 67.34 | 76.80 / 73.63 | 78.40 / 75.58 | 55 / 58 | 244.79 / 252.76 |
| **NAHCTrack** | 77.79 / 76.87 | **77.00** / 76.54 | 81.53 / 79.51 | **84.63** / 82.94 | 38 / 37 | 36.26 / 36.13 |
| NAHCTrack − ByteTrack | +8.99 / +8.81 | +9.64 / +8.97 | +7.54 / +8.87 | +5.31 / +5.25 | −20 / −13 | +31.90 / +31.98 |

精度指标单位为 %，IDSW 为次数，耗时为 ms/帧。末行采用论文中未舍入的 NAHCTrack − ByteTrack 差值。精度采用所选半段评测，耗时沿用已完成的同配置实测记录，按原测量片段的实际帧数加权统计。耗时包含所需的外观特征提取、运动推理、关联、状态更新及输出格式化，SUSHI 包含完整序列离线处理的每帧摊销时间。检测、初始化、预热、评测和文件读写不计入。完整数据见 [92 行 CSV](results/tracker_comparison.csv)，具体口径见[评测说明](docs/evaluation.md)。

[实验结果说明](docs/results.md)还包含组件消融、Q/R 消融、参数敏感性和六种方法的 MOT20 对比。

## 数据集

跟踪精度评测使用以下八个场景的所选半段，各场景均从空轨迹状态开始运行。

<a href="assets/datasets.png"><img src="assets/datasets.png" alt="MVI_40772、MVI_40131、MVI_40992、MVI_63553 与 RoundaboutHD 四个机位" width="100%"></a>

上排从左到右为 MVI_40772、MVI_40131、MVI_40992、MVI_63553，下排为 cam01–cam04。黄框标出真值车辆，插图放大小目标。

| 数据集与来源 | 跟踪精度评测范围 | 处理方式 |
|:--|:--|:--|
| [UA-DETRAC](https://sites.google.com/view/daweidu/projects/ua-detrac) | 原视频一基帧号 MVI_40772 **601–1200**、MVI_40131 **1–822**、MVI_40992 **1–1080**、MVI_63553 **1–702**，共 **3,204 帧**。 | 评测 car 类，保留遮挡、截断目标和无目标帧。原始分辨率 960 × 540，25 FPS。 |
| [RoundaboutHD](https://github.com/siri-rouser/RoundaboutHD) · [数据下载](https://doi.org/10.15125/BATH-01574) | cam01–cam04，每机位取原视频零基帧号 **8100–8999**，共 **3,600 帧**。 | 四种车辆类别合并评测。原始分辨率 3840 × 2160，15 FPS。评测阶段进行停车区域过滤，并保护有效真值对应的匹配。 |

检测输入直接缩放至 640 × 640，预测框映射回原图坐标。已有 [RoundaboutHD Release](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1) 包含每机位 1,800 帧，当前复现脚本自动选择包内 **901–1800 帧**，重新编号为 **1–900** 后从空轨迹开始。图像、标注、映射及缓存保留源数据集的 MIT 许可与作者归属。UA-DETRAC 请从发布方获取。帧号、类别和停车区域规则见[评测说明](docs/evaluation.md)。

## 可视化对比

三组图均保留 **ByteTrack（上行）与 NAHCTrack（下行）**，每行八幅图，面板尺寸统一。三组图的 UA-DETRAC 部分均采用原始 CDFF-DETR，RoundaboutHD 部分均采用剪枝检测器。点击图片可查看完整分辨率的标注。

### 遮挡前后的身份保持

<a href="assets/qualitative-identity.png"><img src="assets/qualitative-identity.png" alt="两个遮挡过程的 ByteTrack 与 NAHCTrack 身份保持对比" width="100%"></a>

MVI_40992 的四个时刻中，ByteTrack 的 ID 为 **6 → 5 → 6 → 6**，NAHCTrack 始终保持 ID 6。cam03 中，ByteTrack 为 **35 → 35 → 未匹配 → 45**，NAHCTrack 始终保持 ID 29。青色框表示与本行首个展示帧的 ID 一致，红色框表示 ID 变化，黄色虚线框标出未匹配目标的真值位置。

### 轨迹连续性

<a href="assets/qualitative-continuity.png"><img src="assets/qualitative-continuity.png" alt="八个场景中单车累计匹配覆盖的两行对比" width="100%"></a>

每列固定一辆车及其在测试片段中的完整有效标注时段。累计覆盖合并不同预测 ID 的有效匹配，每帧只计一次。NAHCTrack 在八个所选目标上的覆盖均高于 ByteTrack。cam01、cam02 和 cam03 分别由 **191/202、180/186、291/323 帧提高至 201/202、185/186、322/323 帧**。灰线为真值轨迹，青色线为实际匹配部分，缺帧处保留断点。

### 漏匹配的空间分布

<a href="assets/qualitative-missmaps.png"><img src="assets/qualitative-missmaps.png" alt="八个场景完整测试半段的空间漏匹配率对比" width="100%"></a>

各列累积场景完整测试半段，长度为 600–1080 帧。黄色至红色表示 32 × 18 网格内 0–100% 的 FN/GT，真值观测不足 5 次的单元不着色，其观测仍计入总数。NAHCTrack 在八段测试中的七段减少了漏匹配。MVI_40772 由 **531/9694 降至 247/9694**；MVI_40131 由 **362/7272 变为 365/7272**，增加 3 次；cam03 由 **343/7638 降至 147/7638**。八个场景的对应计数见[实验结果说明](docs/results.md)。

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
