<div align="center">

<img src="assets/banner.svg" alt="NAHCTrack：噪声自适应与历史校准跟踪" width="100%">

**面向路侧车辆、无需外观网络的多目标跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [快速开始](#快速开始) · [方法](docs/method.md) · [实验结果](#实验结果) · [补充实验](docs/supplementary.md) · [API](docs/api.md)

</div>

<p align="center"><sub>2026 年 10 月 29 日论文与 E1–E4 补充实验 · Python 包 0.2.0 · AGPL-3.0</sub></p>

**NAHCTrack（Noise-Adaptive and History-Calibrated Tracking）** 在 ByteTrack 上结合噪声自适应卡尔曼估计 **CIAN** 与历史校准关联 **HC-IoU**，利用检测置信度和已接受的观测历史维持车辆身份，不需要外观网络或额外的跟踪器权重。仓库原名为 CHART；本次名称更新保留原跟踪机制和默认参数。

<img src="assets/overview.zh-CN.png" alt="NAHCTrack 完整流程：CIAN 预测、高低置信度历史关联、状态更新与轨迹管理" width="100%">

| 组成 | 作用 |
|:--|:--|
| **CIAN** | 用上一次有效匹配的新息调整过程噪声，用当前检测置信度调整观测噪声。 |
| **高置信度 HC-IoU** | 通过运动补偿后的历史重叠修正身份归属，并分两轮恢复剩余丢失轨迹。 |
| **低置信度 HC-IoU** | 用轨迹自身校准的历史区间筛选弱检测，减少缺乏历史支持的续接。 |
| **边缘部署** | 将下一帧的 GPU 检测与当前帧的 CPU 跟踪、显示重叠执行，分别报告吞吐率和延迟。 |

仓库包含跟踪代码、配套 ByteTrack 基线、测试、聚合实验结果与论文选图。**不分发检测器权重、导出模型、原始视频、私有检测缓存或完整部署应用。** 检测器只需按接口提供检测框即可。

## 快速开始

使用 Python 3.10 或更高版本，在克隆后的仓库目录运行：

```bash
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

最新稿包含 **16 种跟踪配置、2 个检测器、2 套数据集**。主表采用 UA-DETRAC 的 4 个序列和 RoundaboutHD 的 4 个机位。下表为 **ByteTrack → NAHCTrack**。

| 数据集 | 检测器 | HOTA ↑ | IDF1 ↑ | 身份切换 ↓ |
|:--|:--|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 73.74 → **76.64** | 89.62 → **92.15** | 7 → **3** |
| UA-DETRAC | 剪枝 CDFF-DETR | 75.85 → **78.70** | 91.10 → **94.19** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 45.06 → **47.72** | 45.69 → **48.50** | 109 → **73** |
| RoundaboutHD | 剪枝 CDFF-DETR | 44.76 → **47.54** | 45.01 → **48.14** | 110 → **71** |

HOTA 和 IDF1 以百分数报告，对 4 个序列等权平均；IDSW 求和。相较 ByteTrack，NAHCTrack 的身份切换总数减少 **35.5%**，在 4 组对比中均达到最低值（含并列）。其主要优势是身份连续性，部分方法的 HOTA 或 IDF1 更高。所选视角参与过方法开发。

<img src="assets/comparison.zh-CN.png" alt="16 种配置的平均处理耗时、IDF1 与身份切换气泡图" width="100%">

横轴为对数尺度的平均处理耗时，纵轴为 IDF1，气泡大小表示 IDSW；空心与实心区分是否使用 ReID。StrongSORT++ 包含离线 AFLink/GSI 的摊销耗时。[完整结果](docs/results.md)与 [64 行数据](results/tracker_comparison.csv)保留了全部方法，包括 FastTracker 和 TrackTrack。

### 检测与跟踪分段耗时

| 设置 | 检测（ms/帧） | 跟踪（ms/帧） | 总耗时（ms/帧） | 速率（FPS） |
|:--|--:|--:|--:|--:|
| UA · CDFF-DETR | 39.56 | 11.37 | 51.35 | 19.5 |
| UA · 剪枝 | 35.60 | 11.31 | 47.33 | 21.1 |
| RoundaboutHD · CDFF-DETR | 48.12 | 73.55 | 122.01 | 8.2 |
| RoundaboutHD · 剪枝 | 44.54 | 72.91 | 117.82 | 8.5 |

上表为 NAHCTrack 的工作站实测。检测含预处理、推理与后处理，跟踪含跟踪器调用及结果整理，总时间另含分段间少量调用开销。[完整计时表](results/timing_stages.csv)给出所有方法与重复间标准差。在线计时不含解码、绘图与写盘；历史和新增批次的线程设置见[评测协议](docs/evaluation.md)，总时间差不能全部归因于跟踪算法。

### 补充实验

| 实验 | 结论 | 数据 |
|:--|:--|:--|
| **E1 · 停车区域评估** | 剪枝 RoundaboutHD 上，固定静止轨迹过滤使 NAHCTrack 的 MOTA 从 −93.52 变为 55.31、IDF1 从 48.14 变为 74.51，IDSW 保持 71。变化来自评价范围。 | [原始](results/parking_original.csv) · [过滤后](results/parking_filtered.csv) |
| **E2 · 参数敏感性** | 六组单参数扫描保留原默认值。过程噪声上限在默认值附近较稳定，各指标最优点并不相同。 | [70 行](results/sensitivity.csv) |
| **E3 · 噪声替换** | 固定关联后，CIAN 在 RoundaboutHD 的 IDSW 最低，为 71；NSA-KF 与 DANKF 式移植的 HOTA 更高，完整保留五组对照。 | [10 行](results/noise_ablation.csv) |
| **E4 · 分段计时** | 直接测量检测与跟踪阶段，区分检测成本和关联开销。StrongSORT++ 保留完整序列的离线处理时间。 | [64 行](results/timing_stages.csv) |

[补充协议与完整分析](docs/supplementary.md) · [八组合模块消融](docs/ablation.md)

<details>
<summary><strong>查看 CIAN、HC-IoU 与参数敏感性图</strong></summary>

<img src="assets/cian.zh-CN.png" alt="CIAN 的标准化新息、置信度映射与因果更新顺序" width="100%">
<img src="assets/history.zh-CN.png" alt="历史重叠、可靠度和高低置信度关联" width="100%">
<img src="assets/sensitivity.zh-CN.png" alt="两个数据集的六组参数扫描" width="100%">

[方法文档](docs/method.md)给出公式和源码对应关系。敏感性耗时来自独立计时批次，保留重复间波动，不据微小均值差宣称稳定加速。

</details>

## 嵌入式部署

最新稿已在 **Jetson Orin Nano Super** 上测试六种推理配置。输入为 `640 × 640`、批大小为 1 时，TRT FP16 的 UA-DETRAC / RoundaboutHD 检测速率为 **27.41 / 21.53 FPS**；相较 PyTorch FP32，检测耗时减少 **62.2% / 59.5%**，每帧能耗减少 **71.6% / 60.7%**，AP 下降 **0.14 / 1.09 个百分点**。[12 组完整数据](results/jetson_backends.csv)。

<img src="assets/schedule.zh-CN.png" alt="串行与帧间重叠调度：传输、推理、跟踪和显示的计时边界" width="100%">

在同批次、每模式重复三次的 720p 视频回放中，帧间重叠使显示吞吐率由 **11.43 提高至 20.31 FPS**，单帧端到端延迟均值则由 **87.39 增至 98.36 ms**。早期回放结果单独留档。论文另已完成 `640 × 480` 路侧采集、跟踪与显示的实地展示，该展示与定量回放测试分别报告。[设备、计时标准与延迟表](docs/deployment.md)。

[剪枝说明](docs/compression.md)保留最新论文检测表。其运算量与 v31 历史 profiler 的报告口径尚未统一，相关数据分别展示，不混算压缩收益。

## 仓库内容

| 位置 | 内容 |
|:--|:--|
| [`src/nahctrack/`](src/nahctrack/) | 新名称下的公开入口 |
| [`src/chart/`](src/chart/) | 共享跟踪实现及旧版兼容入口 |
| [`docs/method.md`](docs/method.md)、[`docs/api.md`](docs/api.md) | 公式、源码说明与接入方式 |
| [`docs/results.md`](docs/results.md)、[`docs/supplementary.md`](docs/supplementary.md) | 主表与 E1–E4 实验 |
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
