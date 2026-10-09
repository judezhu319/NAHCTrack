# Embedded deployment and timing

[README](../README.md) · [Evaluation](evaluation.md) · [Measured values](../results/jetson_replay.csv)

The v31 manuscript's deployment experiment overlaps GPU detection with CPU tracking and drawing. The paired prerecorded-video measurement increases display throughput from **11.25 to 21.34 FPS**. This note records that measured protocol and the updated live-camera test still to be completed. The public package supplies the tracker; the detector weights, TensorRT engine and complete display application are not included.

## Recorded configuration

| Item | Setting |
|:--|:--|
| Device | Jetson Orin Nano Super |
| CPU | Six-core Arm Cortex-A78AE |
| GPU | Ampere, 1,024 CUDA cores and 32 Tensor cores |
| Memory | 8 GB unified memory; 7.4 GiB reported by the system |
| System | Ubuntu 22.04, L4T R36.4.7 |
| Inference runtime | TensorRT 10.3.0, CUDA 12.6.68 |
| Operating mode | MAXN_SUPER; GPU clock limit 1.02 GHz |
| Detector | Pruned UA-DETRAC CDFF-DETR, engine built on the device |
| Network input | 640 × 640, FP16, batch size one |
| Source | Prerecorded 1280 × 720, 30 FPS road-video file |
| Display | 960 × 540 window |

Preprocessing directly resizes the image once to `640 × 640`, converts BGR to RGB and normalizes it. Decoded boxes are mapped back to the source-image coordinates. The detector confidence cutoff is `0.1`; tracking thresholds and buffer settings remain fixed across the paired runs. The [compression note](compression.md) describes the checkpoint family; its workstation detector timings use a different device, precision and timing boundary.

## Overlap consecutive frames

```text
Serial schedule
frame t:     [ GPU detection ][ CPU tracking + drawing ]
frame t+1:                                             [ GPU detection ] ...

Overlapped schedule
GPU:         [ detection t ][ detection t+1 ][ detection t+2 ] ...
CPU:                       [ track/draw t  ][ track/draw t+1 ] ...
```

Only one inference occupies TensorRT at a time. Tracker updates remain ordered by frame, so the next frame cannot update a track before the current frame. The next image can be read and resized while the current inference runs. Repeated history calculations are reused on the CPU without changing the tracking formulas.

A 12-frame paired replay produced identical track rows for serial and overlapped scheduling on the same segment. That check verifies the tested schedule, not a claim that arbitrary asynchronous implementations will be equivalent.

## Paired replay measurement

Both runs use 30 warm-up frames and 180 timed frames. The measured screen loop includes:

```text
video decoding → preprocessing → network execution → box decoding
               → tracking → drawing current boxes → window repaint
```

Annotated-video saving and trajectory trails are disabled. All times below are in milliseconds.

| Schedule | Network | Tracking | Stage sum | Screen interval | Interval P95 | Screen FPS |
|:--|--:|--:|--:|--:|--:|--:|
| Serial | 42.41 | 27.99 | 76.44 | 88.89 | 101.99 | 11.25 |
| Frame overlap | 43.14 | 25.99 | 74.07 | 46.85 | 50.56 | 21.34 |

Screen throughput improves by **1.90×** while network and tracking costs stay similar. Overlap reduces the time between completed display cycles; it does not make the summed stage work disappear. The stage sum covers preprocessing, network, box decoding and tracking. It is distinct from the screen interval and from an individual frame's read-to-output latency.

These are prerecorded-video measurements. They do not establish 30 FPS live-camera operation. A separate full-console run with trajectories and annotated-video saving processed 304 timed frames at 15.52 FPS overall, with 16.64 FPS over the final 30-frame window; that run uses a different output workload.

## Live-camera test to be completed

The manuscript reserves a separate live-camera experiment at native MJPEG capture resolutions of `640 × 480` and `1280 × 720`, keeping detector input at `640 × 640`.

Serial and overlapped runs use the same camera mode and engine, with current boxes and IDs displayed. Use **30 warm-up frames**, then measure each run for **at least 60 seconds**, with video saving and trajectory drawing disabled. Record actual capture and display resolutions, measured input rate, timed duration, queue policy and the application's latency budget.

### Throughput and latency

For `N_out` completed outputs during `T` seconds, report:

$$
F_{\mathrm{out}}=\frac{N_{\mathrm{out}}}{T},\qquad
L_i=t_i^{\mathrm{out}}-t_i^{\mathrm{read}}.
$$

The read timestamp is taken when a complete frame reaches the application; the output timestamp marks completion of its window update. This latency excludes camera exposure and physical screen refresh. Frame reading and queue waiting are included in elapsed run time. Report the P95 of the individual frame latencies, not the P95 of intervals between consecutive outputs.

Use GPU events and host timestamps to delimit the stages without inserting a global synchronization barrier after each stage. Inference includes device transfers and engine execution. The means below describe work per frame; their sum is not the output interval when stages overlap.

| Measurement | Boundary | Serial | Overlap |
|:--|:--|--:|--:|
| Preprocessing, ms | Resize, RGB conversion and normalization | Pending | Pending |
| Inference, ms | Device transfers and TensorRT execution | Pending | Pending |
| Detection postprocessing, ms | Box decoding and coordinate recovery | Pending | Pending |
| CHART tracking, ms | Ordered tracker update | Pending | Pending |
| Drawing / window update, ms | Current boxes, IDs and window update | Pending | Pending |
| Output throughput, FPS | Completed outputs / elapsed seconds | Pending | Pending |
| Read-to-output latency P95, ms | Per-frame read-to-window-update interval | Pending | Pending |
| Processed / dropped frames | Counts over the timed interval | Pending | Pending |

Full-rate operation requires completion throughput to sustain the measured input rate without drops or growing queues, with latency P95 within the stated application budget. The prerecorded result remains separate from this pending test.

### Field images and result record

Reserve two views from the same timed run: **(a)** Jetson, camera, power connection and road view; **(b)** the live interface with vehicle boxes, IDs, native input resolution and completion FPS. Record capture/display resolution, duration, processed and dropped frames, queue policy, overall FPS, serial-to-overlap speedup and read-to-output latency P95 with the images. These fields and the table above remain pending until the test is completed; a single displayed FPS reading does not represent the full timed interval.
