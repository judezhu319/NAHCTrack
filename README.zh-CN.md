<div align="center">

<img src="assets/banner.svg" alt="CHART — 置信度与历史感知的实时目标跟踪" width="100%">

**面向路侧车辆、无需外观特征的 ByteTrack 改进方法。**

[English](README.md) · [简体中文](README.zh-CN.md) · [快速开始](#快速开始) · [方法说明](docs/method.md) · [实验结果](#论文实验结果) · [消融分析](docs/ablation.md) · [API](docs/api.md)

</div>

<p align="center"><sub>论文配套仓库 · 对应第 31 版稿件 · Python 包版本 0.1.0</sub></p>

CHART 利用当前检测的置信度和轨迹的运动历史，改善车辆部分可见、尺度变化和遮挡期间的身份连续性。**CIAN** 自适应调整卡尔曼滤波噪声，**HC-IoU** 为关联引入历史重叠证据。跟踪器**不需要外观编码网络，也不需要跟踪模型权重**。

<p align="center">
  <img src="assets/overview.zh-CN.png" alt="论文完整流程：检测器剪枝、CIAN、高低分 HC-IoU、轨迹身份与 Jetson 重叠部署" width="100%">
</p>

上图沿用论文从检测器准备到路侧部署的完整链路。本仓库公开其中的**跟踪阶段**，检测器权重和部署应用需另行准备。图中 31.9% 的运算量降幅对应 UA-DETRAC 检测器组合。

| 模块 | 作用 |
|:--|:--|
| **CIAN** | 根据上一次成功匹配的创新量调整过程噪声，根据当前检测置信度调整观测噪声。 |
| **高分阶段 HC-IoU** | 用运动补偿后的历史重叠点估计，支持身份恢复。 |
| **低分阶段 HC-IoU** | 用历史重叠区间筛选低置信度的轨迹延续。 |

<details>
<summary><strong>展开 CIAN 与 HC-IoU 机制图</strong></summary>

<img src="assets/cian.zh-CN.png" alt="CIAN 噪声倍率、置信度响应和因果更新顺序" width="100%">

图中的椭圆表示协方差，不是额外的关联门限。过程噪声倍率改变预测不确定性，检测置信度改变匹配框对后验位置的影响。图中过程噪声公式采用简写，实际在乘小目标系数前后各做一次截断，完整表达式见 [方法公式](docs/method.md)。在预测为 100、观测为 110、两项基准方差均为 4 时，置信度 0.2 和 0.9 分别得到后验位置 104.17 和 105.88。

<img src="assets/history.zh-CN.png" alt="运动补偿历史重叠与两个校准关联阶段" width="100%">

高分阶段用点支持恢复身份，低分阶段用区间支持筛选弱观测。完整公式和代码位置见 [方法说明](docs/method.md)。

</details>

本仓库提供跟踪算法、保持一致生命周期的 ByteTrack 基线、检测文件推理、合成示例和测试。**不包含检测器权重、检测器训练数据、原始视频和私有检测缓存。** 用户可以接入任意能输出约定格式检测框的检测器。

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

相对 ByteTrack 的变化同时列出精度收益和时间开销：

| 设置 | Δ HOTA（百分点） | Δ IDF1（百分点） | Δ ID 切换数 | Δ 时间（ms/帧） |
|:--|--:|--:|--:|--:|
| UA · CDFF-DETR | +2.90 | +2.53 | −4 | +18.10 |
| UA · 剪枝 | +2.85 | +3.09 | −2 | +17.21 |
| RoundaboutHD · CDFF-DETR | +2.66 | +2.81 | −36 | +71.76 |
| RoundaboutHD · 剪枝 | +2.78 | +3.13 | −39 | +70.32 |

在实测工作站上，CHART 搭配原始/剪枝检测器的帧率分别为 UA-DETRAC 的 19.5/21.1 FPS 和 RoundaboutHD 的 8.2/8.5 FPS，低于视频源的 25/15 FPS。下方 Jetson 实验测量的是另一套采用重叠调度的部署管线。

<details>
<summary><strong>展开四组身份连续性、精度与处理时间的三维对比</strong></summary>

<img src="assets/comparison.zh-CN.png" alt="四种设置下 ID 切换、IDF1 与完整处理时间的三维对比" width="100%">

红色体积表示在三个坐标上均不优于 CHART、且至少一项严格较差的配置区域。StrongSORT++（†）包含整段序列的 AFLink/GSI 后处理，其时间不是在线延迟。

</details>

[14 种配置完整对比](docs/results.md) · [全部 56 行 CSV](results/tracker_comparison.csv) · [评价与计时口径](docs/evaluation.md) · [复现范围](docs/reproducibility.md)

### 每个模块贡献了什么

八组消融分别考察 **A：CIAN**、**B：高分阶段 HC-IoU** 和 **C：低分阶段 HC-IoU**。单独加入 A，HOTA 提升 0.84–2.19 个百分点。在 A 上加入 B，四种设置的 ID 切换数分别从 6→3、1→0、105→74、105→71。在 AB 上加入 C，HOTA 提升 0.30–0.76 个百分点，四组 IDF1 均提升。

ABC 在八组组合中取得最高 HOTA 和 IDF1，包含并列情况；最少的 ID 切换数不一定来自 ABC。例如，RoundaboutHD 原始检测器下，B 单独启用时为 71 次，ABC 为 73 次。[完整消融表和分析](docs/ablation.md)。

### 检测器压缩

论文在两个数据集上比较 **YOLOv8s、YOLO11s、RT-DETR-R18、CDFF-DETR 和剪枝 CDFF-DETR**。UA-DETRAC 检测器的 149 个对齐层中有 41 层减宽，运算量降低 **31.9%**；RoundaboutHD 组合的运算量降低 **25.9%**，同时涉及 Faster_Block/CGLU 结构调整。

| 数据集 | CDFF-DETR → 剪枝检测耗时（ms） | 耗时降幅 | 检测 AP 变化（百分点） |
|:--|--:|--:|--:|
| UA-DETRAC | 39.27 → 35.43 | 9.8% | +0.27 |
| RoundaboutHD | 31.14 → 23.93 | 23.2% | −0.50 |

上表采用历史五模型检测基准，每个模型 240 次观测，计入预处理、网络执行与检测后处理，与上方完整跟踪耗时来自不同批次。差值按未舍入数据计算。YOLO 模型的运算量和检测耗时更低；这里的压缩收益以未剪枝 CDFF-DETR 为基线。[十组检测器配置、验证输入尺寸和逐层宽度图](docs/compression.md) · [检测器对比 CSV](results/detector_comparison.csv)。

## 部署

在 Jetson Orin Nano Super 上，将下一帧的 GPU 检测与当前帧的 CPU 跟踪、绘制重叠执行后，实测界面吞吐率从 **11.25 FPS 提升至 21.34 FPS**。配对实验输入为 **1280 × 720** 的已录制视频，检测网络输入为 **640 × 640**，采用 FP16、batch size 1。计时包含解码与显示，和工作站上的检测加跟踪计时采用不同口径。

现场摄像头实测和设备照片仍待补充。第 31 版协议规定**预热 30 帧后，每组连续测量至少 60 秒**，分别报告输出吞吐率与读帧完成到界面更新完成的延迟 P95，并记录处理帧数、丢帧数和队列策略。本次跟踪算法发布不包含检测引擎和完整部署应用。[部署说明](docs/deployment.md) 给出并行时序、已有重放数据和现场测试记录表。

## 仓库内容

| 路径 | 内容 |
|:--|:--|
| [`src/chart/`](src/chart/) | 对外 API 与跟踪算法实现 |
| [`examples/`](examples/) | 小型合成检测输入 |
| [`tests/`](tests/) | 可执行的跟踪器检查 |
| [`docs/method.md`](docs/method.md) | CIAN、HC-IoU 与代码对应关系 |
| [`docs/api.md`](docs/api.md) | 输入输出、文件格式与轨迹生命周期 |
| [`docs/evaluation.md`](docs/evaluation.md) | 数据集、指标与计时口径 |
| [`docs/results.md`](docs/results.md) | 14 种跟踪配置的完整对比 |
| [`docs/ablation.md`](docs/ablation.md) | 八组消融与模块贡献 |
| [`docs/compression.md`](docs/compression.md) | 五检测器对比、压缩与逐层宽度图 |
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
