# NAHCTrack

**面向路侧车辆的噪声自适应与历史校准跟踪。**

[English](README.md) · [简体中文](README.zh-CN.md) · [方法](docs/method.md) · [检测器](docs/detectors.md) · [实验结果](docs/results.md) · [API](docs/api.md)

NAHCTrack 在 ByteTrack 上结合 **CIAN** 与 **HC-IoU**：前者自适应调整卡尔曼过程噪声和观测噪声，后者利用已接受的检测框历史校准关联。跟踪器不需要外观网络或额外训练的跟踪权重。

<img src="assets/overview.png" alt="NAHCTrack：噪声自适应预测与历史校准关联" width="100%">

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

提供用于 UA-DETRAC 和 RoundaboutHD 的两套**未剪枝 CDFF-DETR 检测器，每套约 12.3M 参数**，包含 FP32 ONNX 权重与推理代码。不提供剪枝后的检测器权重。

```bash
python -m pip install -e ".[detector]"
gh release download cdff-detr-v1 --repo judezhu408/NAHCTrack --dir weights
python examples/track_video.py --weights weights/cdff_detr_ua.onnx --dataset ua --source input.mp4 --output runs/tracks.txt
```

RoundaboutHD 使用 `cdff_detr_roundhd.onnx` 和 `--dataset roundhd`。下载方式、预处理与输出格式见[检测器说明](docs/detectors.md)。

## 实验结果

下表采用原始 CDFF-DETR 检测器，数值依次为配套 ByteTrack 基线 → NAHCTrack。

| 数据集 | HOTA ↑ | AssA ↑ | IDF1 ↑ | ID 切换 ↓ |
|:--|--:|--:|--:|--:|
| UA-DETRAC | 74.59 → **80.96** | 74.85 → **80.98** | 90.77 → **94.08** | 5 → **2** |
| RoundaboutHD | 67.60 → **76.60** | 65.79 → **75.82** | 77.01 → **82.89** | 102 → **67** |

每个数据集使用四个视角，百分比指标取视角等权平均，IDSW 累加；这些视角也用于参数开发。RoundaboutHD 采用已说明的[停车区域评测规则](docs/evaluation.md)。上述两种设置的跟踪耗时分别为 13.14 / 36.26 ms/帧，**不含检测、解码与显示**。

[完整对比](docs/results.md)保留论文中 22 种配置与四种数据集–检测器设置，包括剪枝检测器的实验结果。[CSV 数据](results/)同时提供模块消融与参数敏感性实验。

## 开发与引用

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

代码配套 NAHCTrack 论文，正式出版信息与论文链接将在可用后补充。引用本实现时，请使用 **NAHCTrack — Noise-Adaptive and History-Calibrated Tracking**。

实现基于 [ByteTrack](https://github.com/FoundationVision/ByteTrack) 与 [BoxMOT](https://github.com/mikel-brostrom/boxmot)，采用 [AGPL-3.0](LICENSE) 许可证，保留的上游许可见[第三方声明](THIRD_PARTY_NOTICES.md)。旧 `chart` 导入与 `chart-mot` 命令继续兼容。
