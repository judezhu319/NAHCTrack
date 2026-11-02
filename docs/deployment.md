# Embedded deployment and timing

[README](../README.md) · [Evaluation](evaluation.md) · [Backend results](../results/jetson_backends.csv) · [Replay results](../results/jetson_replay.csv)

Deployment combines TensorRT FP16 detection with ordered NAHCTrack updates and overlap between consecutive frames. Six backend configurations quantify detector accuracy, speed, memory and energy. A three-repeat scheduling replay using the frozen deployment configuration increases display throughput from **11.43 to 20.31 FPS**, with read-to-display latency increasing from **87.39 to 98.36 ms**. The latest manuscript also demonstrates a live 640 × 480 camera-to-display system. The public package supplies the tracker; detector weights, engines and the complete display application are not included.

## Platform and detector benchmark

| Item | Setting |
|:--|:--|
| Device | Jetson Orin Nano Super |
| CPU | Six-core Arm Cortex-A78AE |
| GPU | Ampere, 1,024 CUDA cores and 32 Tensor cores |
| Memory | 8 GB unified memory |
| System | Ubuntu 22.04 |
| Inference runtime | TensorRT 10.3.0, CUDA 12.6.68 |
| Operating mode | MAXN_SUPER |
| Locked clocks | CPU 1,728 MHz; GPU 1,020 MHz; EMC 3,199 MHz |
| Detectors | Dataset-specific pruned CDFF-DETR checkpoints |
| Network input | 640 × 640, batch size one |
| Backends | PyTorch FP32, ONNX Runtime CUDA FP32, TensorRT FP32 / FP16 / INT8 / INT4 |

The TensorRT engines are built on the device from the corresponding FP32 ONNX model. Detector input preprocessing is shared across the six configurations. Accuracy uses **542 UA-DETRAC images and 3,088 RoundaboutHD images**, excluding the quantization-calibration images. These are subsets of the 1,044 / 3,600-image full validation sets used in the [workstation detector comparison](compression.md). The RoundaboutHD tracking parking-region rule is not applied to detector AP.

Each backend uses three timing rounds with 30 warm-up calls and 80 timed images per round: **240 timed observations per dataset**. Time covers preprocessing, host/device transfers, synchronized network execution, query decoding and sorting. It excludes file reading, image decoding, AP matching, tracking and display. Detector rate is the reciprocal of mean detector time.

The FP16 engine permits FP16 and TF32. INT8 uses explicit Q/DQ post-training quantization; INT4 quantizes constant-weight GEMM operations, with other operations retaining floating-point execution. Memory and energy use three 60-second windows with fixed decoded source frames. Peak unified-memory use is MemTotal − MemAvailable, sampled every 100 ms. Energy per frame is integrated module-input-rail power divided by the completed frame count, without subtracting idle power. File size denotes the PyTorch checkpoint, ONNX model or TensorRT engine as appropriate; memory includes the operating system and other processes.

### UA-DETRAC

| Backend | AP50, % | AP, % | Detector time, ms | Detector rate, FPS | File, MiB | Peak memory, MiB | Energy, J/frame |
|:--|--:|--:|--:|--:|--:|--:|--:|
| PyTorch FP32 | 97.47 | 85.46 | 96.60 | 10.35 | 17.35 | 5007.6 | 1.6750 |
| ONNX Runtime FP32 | 97.46 | 85.47 | 87.20 | 11.47 | 34.44 | 4383.3 | 1.2419 |
| TensorRT FP32 | 97.48 | 85.48 | 80.08 | 12.49 | 42.19 | 4165.3 | 1.0966 |
| **TensorRT FP16** | **97.47** | **85.32** | **36.48** | **27.41** | **21.93** | **4174.9** | **0.4763** |
| TensorRT INT8 | 97.26 | 85.12 | 41.43 | 24.14 | 14.50 | 4131.2 | 0.5047 |
| TensorRT INT4 | 96.60 | 79.51 | 41.62 | 24.03 | 20.75 | 4152.1 | 0.4608 |

### RoundaboutHD

| Backend | AP50, % | AP, % | Detector time, ms | Detector rate, FPS | File, MiB | Peak memory, MiB | Energy, J/frame |
|:--|--:|--:|--:|--:|--:|--:|--:|
| PyTorch FP32 | 92.06 | 83.83 | 114.68 | 8.72 | 17.49 | 4743.5 | 1.2732 |
| ONNX Runtime FP32 | 92.05 | 83.83 | 110.38 | 9.06 | 34.92 | 4378.0 | 1.2740 |
| TensorRT FP32 | 92.05 | 83.83 | 97.67 | 10.24 | 42.28 | 4167.0 | 1.1228 |
| **TensorRT FP16** | **92.03** | **82.74** | **46.45** | **21.53** | **21.96** | **4130.6** | **0.5005** |
| TensorRT INT8 | 92.05 | 82.63 | 50.50 | 19.80 | 14.36 | 4142.4 | 0.5191 |
| TensorRT INT4 | 85.96 | 53.78 | 45.39 | 22.03 | 21.22 | 4135.9 | 0.4897 |

These tables reproduce the rounded October 26 locked-clock experiment report; the CSV labels them `manuscript_reported_rounded`. The available local records support the report transcription and protocol, but do not contain the complete locked-clock per-frame and telemetry logs. They are not new measurements from this repository update.

FP16 reduces detector time by 62.2% on UA-DETRAC and 59.5% on RoundaboutHD relative to PyTorch FP32, with AP decreases of 0.14 and 1.09 percentage points. Energy per frame falls by 71.6% and 60.7%. INT8 produces smaller engine files but is slower than FP16 on both datasets. INT4 reduces RoundaboutHD detector time by a further 2.3%, at an AP loss of 28.96 points relative to FP16. FP16 therefore provides the tested accuracy–speed balance used by the display system.

## Overlap consecutive frames

The CPU reads and preprocesses frame n while detection of frame n−1 runs. It collects the preceding result, submits inference for frame n, and then postprocesses, tracks and draws frame n−1.

    CPU: read/preprocess n → collect n−1 → enqueue n → postprocess/track/draw n−1
    GPU:                       finish n−1 → transfer/infer/return n

Only one inference occupies the engine at a time. Tracker updates and display outputs remain in frame order. The schedule overlaps GPU work for the next frame with CPU work for the preceding frame without changing NAHCTrack's matching formulas.

## Paired replay: throughput and latency

The replay uses a 1280 × 720, 30 FPS prerecorded road video, the UA-DETRAC pruned detector in TensorRT FP16, 640 × 640 network input, batch size one and a 960 × 540 display window. Video saving and trajectory trails are disabled. Each mode has **three runs**, each with **30 warm-up frames and 180 timed outputs**. All six runs completed their timed outputs.

Both schedules use the same frozen deployment tracker: high-confidence threshold 0.45, observation-noise exponent 1.5, minimum observation/process-noise multipliers 0.5 / 0.5, and small-target damping enabled. The current Sensors tracker defaults were selected later and have not been retimed on Jetson. This experiment isolates the scheduling change within the deployed configuration.

The screen loop includes video reading, preprocessing, inference and transfers, box decoding, tracking, drawing and the first software window paint. Its quantities have separate boundaries:

| Quantity | Boundary |
|:--|:--|
| GPU time, G | CUDA-event duration covering host-to-device transfer, inference and device-to-host transfer |
| Tracking time, T | CPU association and track update, excluding inference waiting and drawing |
| Output interval, C | Time between consecutive completed software paints |
| Frame latency, L | Start of reading a frame to that frame's first completed software paint |
| Display rate, F | 1000 / mean C within each run |

The table gives the mean and sample standard deviation of the three per-run statistics. P95 is calculated within each run before averaging. Each run provides 179 output intervals. FPS is averaged across the three per-run reciprocals, so it need not equal the reciprocal of the displayed mean interval.

| Quantity | Serial | Frame overlap |
|:--|--:|--:|
| GPU time G, ms | 41.66 ± 2.03 | 31.75 ± 5.75 |
| Tracking time T, ms | 25.87 ± 0.84 | 25.51 ± 0.44 |
| Output interval C, ms | 87.59 ± 3.52 | 49.25 ± 1.07 |
| Output interval P95, ms | 97.62 ± 3.97 | 53.01 ± 1.50 |
| Frame latency L, ms | 87.39 ± 3.48 | 98.36 ± 2.13 |
| Frame latency P95, ms | 97.41 ± 3.95 | 104.98 ± 3.13 |
| Display rate F, FPS | 11.43 ± 0.45 | 20.31 ± 0.45 |

Overlap improves display throughput by **77.7%** and reduces the mean output interval by **43.8%**. The cost is a **12.6%** increase in mean frame latency and a **7.8%** increase in latency P95. GPU and CPU stage times cannot be added to obtain the output interval under overlap. The software timestamps exclude camera exposure and physical screen refresh.

The [replay CSV](../results/jetson_replay.csv) uses one consistent six-run measurement set; the [per-run CSV](../results/jetson_replay_runs.csv) retains all six repeat summaries. The earlier 11.25 → 21.34 FPS replay is retained in the [v31 archive](../results/archive/v31_jetson_replay.csv). The Sensors manuscript still combines that earlier mean interval and FPS with stage and latency values from the later repeat experiment. The same values are recorded in the [manuscript transcription](../results/archive/manuscript_20261029_jetson_replay.csv), separately from the consistent measurements above.

## Live-camera demonstration

The latest manuscript includes a completed field demonstration with a camera, Jetson, pruned FP16 detector and NAHCTrack display interface. Its native camera view is 640 × 480; detector input remains 640 × 640, and outputs are mapped back to the source view for vehicle boxes and IDs.

The field images establish the capture-to-display setup. Their instantaneous interface FPS readings are separate from the timed replay above and do not establish a full-interval live-camera throughput. A timed live-camera result should retain the capture and display resolutions, measured input rate, completed/dropped counts, duration, queue policy and read-to-paint latency P95 together.
