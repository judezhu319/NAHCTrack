# NAHCTrack

**NAHCTrack：基于噪声自适应估计与历史校准关联的路侧车辆跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [方法](docs/method.md) · [检测器](docs/detectors.md) · [剪枝](docs/pruning.md) · [RoundaboutHD 复现](docs/roundabout_reproduction.md) · [实验结果](docs/results.md) · [API](docs/api.md)

NAHCTrack 在 ByteTrack 基础上，通过运动和几何信息跟踪被遮挡或表观尺寸发生变化的车辆，无需外观重识别网络。**CIAN** 根据预测误差和检测置信度调整卡尔曼噪声。**HC-IoU** 将候选框与轨迹近期的位置及尺度变化进行比较，判断检测结果应归属哪条轨迹。

**复现 RoundaboutHD 结果。** 使用同一组原始 CDFF-DETR 检测结果，ByteTrack 的 HOTA、IDF1 和 ID 切换数分别为 **68.80、79.32 和 58**，NAHCTrack 分别为 **77.79、84.63 和 38**。下载检测缓存和标注即可复算跟踪指标，也可下载原始检测器和相机图像重新推理。[复现步骤](docs/roundabout_reproduction.md)

[RoundaboutHD 原始检测模型](https://github.com/judezhu408/NAHCTrack/releases/download/cdff-detr-v1/cdff_detr_roundhd.onnx) · [RoundaboutHD 数据下载](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1)

## 整体框架

<a href="assets/overview.png"><img src="assets/overview.png" alt="检测器压缩、噪声自适应与历史校准跟踪以及边缘部署整体框架" width="100%"></a>

CIAN 使用上一次保存的归一化新息调整过程噪声，并根据当前检测置信度调整观测噪声。HC-IoU 沿轨迹的位置和尺度变化趋势，将候选框反投影到历史帧。跨帧几何一致性用于修正高置信度检测的轨迹归属、恢复丢失轨迹，以及利用低置信度检测延续已有轨迹。[方法与公式](docs/method.md)

## 主要结果

<a href="assets/comparison.png"><img src="assets/comparison.png" alt="23 种配置在四种半段评测设置下的 IDSW、HOTA 与 IDF1 三维对比" width="100%"></a>

红色空心星形表示 NAHCTrack，空心与实心标记分别表示未启用和启用 ReID。虚线箭头由 ByteTrack 指向 NAHCTrack。上、下两排分别为 UA-DETRAC 与 RoundaboutHD，左、右两列分别为原始与剪枝 CDFF-DETR。轴旁标记是同一组指标的投影。UA-DETRAC 面板聚焦结果密集区，范围外的 C-TWiX 与 SUSHI 数值完整列在下方表格中。阴影区域表示 IDSW 不少于 NAHCTrack，且 HOTA、IDF1 均不高于 NAHCTrack 的区域。

相较于 ByteTrack，四种设置的 HOTA 提高 **6.22–8.99 个百分点**，IDF1 提高 **2.93–5.31 个百分点**，ID 切换次数按四种设置合计从 **114 降至 77**。使用剪枝检测器时，NAHCTrack 在 UA-DETRAC 上的 HOTA、AssA 和 IDF1 均排名第一。使用原始检测器时，它在 RoundaboutHD 上的 AssA 和 IDF1 排名第一。两个数据集的跟踪耗时分别约为 **13.2 和 36.2 ms/帧**，相对 ByteTrack 增加的时间主要来自高置信度阶段的历史一致性检查。[组件消融结果](docs/results.md)

## 评测表格

论文表 3 和表 4 对比了 **22 种跟踪器与 NAHCTrack**。每格依次列出 **原始／剪枝 CDFF-DETR** 的结果。† 表示使用 ReID，‡ 表示离线序列关联。CATrack 根据其原论文的方法描述复现。每种检测设置下的最优值以粗体标出，并列值均加粗。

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

在 **MOT20** 四段行人序列的后半段，NAHCTrack 相比 ByteTrack 将 HOTA 从 **68.04 提高到 69.47**，ID 切换从 **1,100 次降到 1,056 次**。在这组密集行人场景中，跟踪耗时也从 45.84 增至 1,165.37 ms/帧。[MOT20 对比与消融结果](docs/results.md)

LAMP 与 DepGraph 结构化剪枝使 CDFF-DETR 的参数量减少 **27.6%**，计算量减少 **27.9%**。在 Jetson 上使用同一剪枝检测器和 TensorRT FP16，采用帧间 CPU/GPU 并行后，1280 × 720 视频的显示帧率从 **11.25 升至 21.34 fps**，单帧从读取到显示的平均延迟从 **87.39 增至 98.36 ms**。[实验数据表](results/README.md)

## 数据集

跟踪精度评测使用以下八个场景的所选半段，各场景均从空轨迹状态开始运行。

<a href="assets/datasets.png"><img src="assets/datasets.png" alt="MVI_40772、MVI_40131、MVI_40992、MVI_63553 与 RoundaboutHD 四个机位" width="100%"></a>

上排从左到右为 MVI_40772、MVI_40131、MVI_40992、MVI_63553，下排为 cam01–cam04。黄框标出真值车辆，插图放大小目标。

| 数据集与来源 | 跟踪精度评测范围 | 处理方式 |
|:--|:--|:--|
| UA-DETRAC | 原视频帧号从 1 开始。MVI_40772 **601–1200**、MVI_40131 **1–822**、MVI_40992 **1–1080**、MVI_63553 **1–702**，共 **3,204 帧**、24,133 个标注框、199 个车辆身份。 | 评测 car 类，保留遮挡和截断目标以及无目标帧。原始分辨率 960 × 540，25 fps。 |
| [RoundaboutHD 官方数据归档](https://doi.org/10.15125/BATH-01574) | cam01–cam04 独立评测。原视频帧号从 0 开始，每机位取 **8100–8999**，合计 **3,600 帧**、25,416 个有效标注框、133 个车辆身份。 | 四种车辆类别合并评测。原始分辨率 3840 × 2160，15 fps。停车区域过滤时保留与有效真值匹配的预测框。 |

检测输入直接缩放至 640 × 640，预测框映射回原图坐标。RoundaboutHD 复现子集包含每机位 1,800 帧。脚本选取包内 **901–1800 帧**，重新编号为 **1–900**，两种跟踪器均从空轨迹状态开始。子集保留原作者署名与 MIT 许可。[下载复现子集](https://github.com/judezhu408/NAHCTrack/releases/tag/roundabout-reproduction-v1) · [评测口径](docs/evaluation.md)

## 可视化对比

三组图均保留 **ByteTrack（上行）与 NAHCTrack（下行）**，每行八幅图，面板尺寸统一。三组图的 UA-DETRAC 部分均采用原始 CDFF-DETR，RoundaboutHD 部分均采用剪枝检测器。点击图片可查看完整分辨率的标注。

### 遮挡前后的身份保持

<a href="assets/qualitative-identity.png"><img src="assets/qualitative-identity.png" alt="两个遮挡过程的 ByteTrack 与 NAHCTrack 身份保持对比" width="100%"></a>

MVI_40992 的四个时刻中，ByteTrack 的 ID 为 **6 → 5 → 6 → 6**，NAHCTrack 始终保持 ID 6。cam03 中，ByteTrack 为 **35 → 35 → 未匹配 → 45**，NAHCTrack 始终保持 ID 29。青色框表示与本行首个展示帧的 ID 一致，红色框表示 ID 变化，黄色虚线框标出未匹配目标的真值位置。

### 轨迹连续性

<a href="assets/qualitative-continuity.png"><img src="assets/qualitative-continuity.png" alt="八个场景中单车累计匹配覆盖的两行对比" width="100%"></a>

每列展示一辆车在测试片段内的完整标注轨迹。即使预测 ID 改变，有效匹配仍计入覆盖帧数，每帧只计一次。NAHCTrack 在 8 辆示例车上均比 ByteTrack 覆盖更多帧，其中 cam03 从 **291/323 提高至 322/323**，cam04 从 **201/221 提高至 221/221**。灰线表示真值轨迹，青色表示实际匹配的部分。论文完整的五种跟踪器对比中，NAHCTrack 在 8 辆车中的 7 辆上覆盖帧数单独排名第一。

### 漏匹配的空间分布

<a href="assets/qualitative-missmaps.png"><img src="assets/qualitative-missmaps.png" alt="八个场景完整测试半段的空间漏匹配率对比" width="100%"></a>

图中按 32 × 18 网格统计整个测试片段的漏匹配率（FN/GT），真值观测少于 5 次的网格留白。图示两种跟踪器相比，NAHCTrack 在 **8 个场景中的 7 个**减少了漏匹配。cam03 从 **343/7,638 降至 147/7,638**，MVI_40131 从 **362/7,272 增至 365/7,272**。论文完整的五种跟踪器对比中，NAHCTrack 在 6 个场景的全图统计以及 8 个场景各自的红框区域内，漏匹配数均为最少。[八个场景的计数](docs/results.md)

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

论文英文题名为 *NAHCTrack: Roadside vehicle tracking with noise-adaptive estimation and history-calibrated association*。

实现基于 [ByteTrack](https://github.com/FoundationVision/ByteTrack) 与 [BoxMOT](https://github.com/mikel-brostrom/boxmot)，采用 [AGPL-3.0](LICENSE) 许可证，保留的上游许可见[第三方声明](THIRD_PARTY_NOTICES.md)。旧 `chart` 导入与 `chart-mot` 命令继续兼容。
