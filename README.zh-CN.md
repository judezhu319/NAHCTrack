<div align="center">

<img src="assets/banner.svg" alt="CHART — 置信度与历史感知的实时目标跟踪" width="100%">

**面向路侧车辆、无需外观特征的 ByteTrack 改进方法。**

[English](README.md) · [简体中文](README.zh-CN.md) · [快速开始](#快速开始) · [方法说明](docs/method.md) · [实验结果](#论文实验结果) · [API](docs/api.md)

</div>

CHART 利用当前检测的置信度和轨迹的运动历史，改善车辆部分可见、尺度变化和遮挡期间的身份连续性。**CIAN** 自适应调整卡尔曼滤波噪声，**HC-IoU** 为关联引入历史重叠证据。跟踪器**不需要外观编码网络，也不需要跟踪模型权重**。

<p align="center">
  <img src="assets/overview.png" alt="CHART 流程：自适应预测、高分身份恢复、低分观测筛选和自适应更新" width="100%">
</p>

| 模块 | 作用 |
|:--|:--|
| **CIAN** | 根据上一次成功匹配的创新量调整过程噪声，根据当前检测置信度调整观测噪声。 |
| **高分阶段 HC-IoU** | 用运动补偿后的历史重叠点估计，支持身份恢复。 |
| **低分阶段 HC-IoU** | 用历史重叠区间筛选低置信度的轨迹延续。 |

本仓库提供跟踪算法、保持一致生命周期的 ByteTrack 基线、检测文件推理、合成示例和测试。**不包含检测器权重、检测器训练数据、视频和私有检测缓存。** 用户可以接入任意能输出约定格式检测框的检测器。

## 快速开始

在独立虚拟环境中使用 Python 3.10 或更高版本，进入仓库目录后运行：

```bash
python -m pip install -e .
python -m chart demo --output runs/demo
```

示例会在本地生成合成检测、跟踪结果和 SVG 预览。需要动画时，安装可选依赖：

```bash
python -m pip install -e ".[demo]"
python -m chart demo --output runs/demo --gif
```

<p align="center">
  <img src="assets/synthetic_demo.gif" alt="合成检测与 CHART 跟踪身份随时间变化的示例" width="780">
  <br><sub>此动画用于展示输入输出流程，不是数据集实验，也不作为跟踪精度证据。</sub>
</p>

### 接入自己的检测器

```python
import numpy as np
from chart import CHART

tracker = CHART(frame_rate=30)

# 每行：x1、y1、x2、y2、置信度、类别编号。
# 坐标是原图中的像素坐标，不是归一化坐标。
detections = np.array([[120, 80, 200, 160, 0.92, 0]], dtype=np.float32)
tracks = tracker.update(detections, image_shape=(540, 960))
# 输出每行：x1、y1、x2、y2、轨迹 ID、置信度、类别编号、检测索引。
```

**每一帧都调用一次** `update`，没有检测时也应传入空数组。新视频开始前调用 `tracker.reset()`。默认关联不按类别分组；需要避免跨类别匹配时，请先筛选目标类别。详细约定见 [API 文档](docs/api.md)。

### 从检测文件运行

```bash
python -m chart track \
  --detections examples/detections.csv \
  --output runs/tracks.txt \
  --height 540 --width 960 \
  --frame-rate 30 --num-frames 180
```

CSV 表头为 `frame,x1,y1,x2,y2,score,class_id`，帧号从 1 开始。命令输出 10 列 MOT 风格结果；空帧、类别字段及输出含义见 [文件格式说明](docs/api.md#detection-files-and-mot-style-output)。

## 论文实验结果

论文在 4 段 UA-DETRAC 视频和 4 个 RoundaboutHD 视角上，分别使用 CDFF-DETR 及其剪枝版本进行对比。下表展示 **ByteTrack → CHART**，指标箭头表示更优方向。

| 数据集 | 检测器 | HOTA ↑ | IDF1 ↑ | ID 切换数 ↓ |
|:--|:--|--:|--:|--:|
| UA-DETRAC | CDFF-DETR | 73.74 → **76.64** | 89.62 → **92.15** | 7 → **3** |
| UA-DETRAC | CDFF-DETR，剪枝 | 75.85 → **78.70** | 91.10 → **94.19** | 2 → **0** |
| RoundaboutHD | CDFF-DETR | 45.06 → **47.72** | 45.69 → **48.50** | 109 → **73** |
| RoundaboutHD | CDFF-DETR，剪枝 | 44.76 → **47.54** | 45.01 → **48.14** | 110 → **71** |

HOTA 和 IDF1 以百分数表示，按 4 个序列或视角等权平均；ID 切换数累加。CHART 在全部 4 组设置中改善 ByteTrack，并在 14 种对比配置中取得最少的 ID 切换，其中一组并列。该结论不表示 CHART 在所有跟踪器中均获得最高 HOTA 或 IDF1。这些视角参与过方法开发，因此属于内部验证结果。

[查看 CSV 数据](results/paper_summary.csv) · [评价与计时口径](docs/evaluation.md) · [复现范围](docs/reproducibility.md)

## 部署

在 Jetson Orin Nano Super 上，将下一帧的 GPU 检测与当前帧的 CPU 跟踪、绘制重叠执行后，实测界面吞吐率从 **11.25 FPS 提升至 21.34 FPS**。配对实验输入为 **1280 × 720** 的已录制视频，检测网络输入为 **640 × 640**，采用 FP16、batch size 1。计时包含解码与显示，和工作站上的检测加跟踪计时采用不同口径。

本次跟踪算法发布不包含检测引擎和完整部署应用。[部署说明](docs/deployment.md) 给出并行时序、实测各阶段时间及待进行的现场摄像头测试标准。

## 仓库内容

| 路径 | 内容 |
|:--|:--|
| [`src/chart/`](src/chart/) | 对外 API 与跟踪算法实现 |
| [`examples/`](examples/) | 小型合成检测输入 |
| [`tests/`](tests/) | 可执行的跟踪器检查 |
| [`docs/method.md`](docs/method.md) | CIAN、HC-IoU 与代码对应关系 |
| [`docs/api.md`](docs/api.md) | 输入输出、文件格式与轨迹生命周期 |
| [`docs/evaluation.md`](docs/evaluation.md) | 数据集、指标与计时口径 |
| [`docs/reproducibility.md`](docs/reproducibility.md) | 开源边界与复现步骤 |
| [`results/`](results/) | 论文汇总数据的公开副本 |

需要进行精确的参考结果回归时，先安装已验证的依赖版本，再运行测试：

```bash
python -m pip install -r configs/requirements-tested.txt
python -m pip install -e ".[dev]"
python -m pytest
```

## 论文与致谢

**CHART: Confidence- and History-Aware Real-Time Tracking for Roadside Vehicles**

论文正在准备发表。公开论文链接和经核实的引用信息将在可用后补充。

CHART 基于 [ByteTrack](https://github.com/FoundationVision/ByteTrack) 及 [BoxMOT](https://github.com/mikel-brostrom/boxmot) 的实现扩展。ByteTrack 采用 MIT 许可，本仓库包含的 BoxMOT 衍生代码遵循 AGPL-3.0。仓库整体采用 [AGPL-3.0](LICENSE)；来源及保留声明见 [第三方声明](THIRD_PARTY_NOTICES.md)。
