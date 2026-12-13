# 1000 类物体分类（KPU 首个 AI 视觉项目）

日期：2026-12-13

> ⚠️ **失败记录（2026-12-13 实测）**：此模型（4.2MiB）超过 minimum 固件的 KPU
> 可用内存（约 3MB），`kpu.load(0x300000)` 报
> `ValueError: kpu: load error:2006, ERR_NO_MEM`，白屏无法运行。
> **已改用人脸检测模型**（336KB），见 [find-face.md](find-face.md)。本文档保留作失败分析存档。

这是本仓库第一个真正跑 KPU 的 AI 视觉项目。在「摄像头实时预览」基础上，加载
Mobilenet V1 模型，让 K210 的 KPU 本地推理识别物体类别。

> 目标：跑通完整链路 `采集 → KPU 推理 → 屏幕渲染`，为后续人脸识别 / 二维码 / 检测打地基。

## 结论先行（已核实，非凭记忆）

| 项目 | 事实 | 来源 |
|------|------|------|
| 官方脚本文件名 | `mobilenetv1_1000class.py`（仓库内不带点前缀） | Sipeed `MaixPy-v1_scripts` 仓库 |
| 模型加载方式 | `kpu.load(0x300000)`，模型**单独烧录**到 Flash 地址 0x300000 | 官方脚本第 26/50 行 |
| 模型文件 | `mobilenet_0x300000.kfpkg`，3,802,778 字节（约 3.6 MB） | dl.sipeed.com 实测 HEAD 200 |
| 模型体积 | 4.2 MiB（文档口径，与文件大小对得上） | 官方 README |
| 推理 API | `kpu.forward(task, img)` 返回特征向量，取 `max()` 下标查标签 | 官方脚本第 32-36 行 |
| 分类 vs 检测 | 这是**分类器**（整图判一类），**不是** yolo 检测（不画框） | 代码逻辑 |
| 固件要求 | minimum 版 + 缩小 GC 堆 | 官方 README |
| 标签文件 | `labels.txt`，1000 行，ImageNet 格式 | 官方仓库 |

## 三个前提（缺一不可）

1. **固件**：MaixPy v0.6.2 minimum —— ✅ 你已烧录 `firmware/maixpy_minimum.bin`。
2. **模型**：`mobilenet_0x300000.kfpkg` 烧录到 Flash 0x300000 —— ⬜ **尚未烧录**。
3. **标签**：`labels.txt` 上传到板子文件系统 —— ⬜ **尚未上传**。

## 部署步骤

### 第 0 步：确认板子进 ISP 模式

模型烧录走 ISP 串口（`/dev/cu.usbserial-00320000000`），和烧固件同一套时序：

```
拔 USB → 按住 BOOT → 插 USB → 松开 BOOT
```

详见 [flashing.md](flashing.md) 坑 2。

### 第 1 步：烧录模型到 Flash 0x300000

```bash
# 模型是 .kfpkg 打包格式，用 kflash 烧录（它会自动定位到 0x300000 地址）
.venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio \
  <mobilenet_0x300000.kfpkg 路径>
```

> ⚠️ 关键点：`.kfpkg` 是「固件 + 模型」的打包格式，内含烧录地址偏移信息。
> 官方模型文件烧录后落在 Flash 0x300000，脚本里 `kpu.load(0x300000)` 才能读到。
> **不要**手动指定其它地址。
>
> 若烧模型时把 main.py 也擦了，烧完模型后需重新部署 main.py（见第 3 步）。

模型下载（已实测可用）：

```bash
curl -L -o /tmp/mobilenet_0x300000.kfpkg \
  "https://dl.sipeed.com/MAIX/MaixPy/model/mobilenet_0x300000.kfpkg"
# 校验大小应为 3,802,778 字节
```

### 第 2 步：缩小 GC 堆（给模型腾内存）

模型 4.2 MiB，官方要求先缩小 GC 堆再跑。**在 REPL 里执行一次**（执行后板子会重启）：

```python
from Maix import utils
import machine

utils.gc_heap_size(256*1024)
machine.reset()
```

> 注意：这一步**改的是固件运行参数**，重启后生效，之后每次开机都保持这个 GC 堆大小。
> 若之后要跑别的不用大模型的项目，可再改回来（默认 512KB，`utils.gc_heap_size(512*1024)`）。

### 第 3 步：上传脚本 + labels.txt

把 `scripts/classifier_1000.py` 存成板子 `/flash/main.py`，`labels.txt` 上传到同目录。

- **labels.txt 来源**：Sipeed 官方仓库 `MaixPy-v1_scripts/machine_vision/mobilenet_1000_class/labels.txt`（1000 行）。
- 上传方式：MaixPy IDE「保存到设备」（可保留中文注释），或 uPyLoader。
- 注意：串口 REPL 逐行 write 会丢中文，但本脚本中文只有注释和 print，逻辑完整，功能不受影响。

### 第 4 步：复位，观察屏幕

复位后 `main.py` 自动运行，屏幕应显示：

```
0.9234
goldfish, Carassius auratus
t:45ms
```

第一行是置信度（0~1），第二行是识别出的类别名，第三行是单帧推理耗时。

## 脚本说明

- `scripts/classifier_1000.py`：基于官方脚本，已按你的硬件微调：
  - 屏幕用 `lcd.init(type=1, freq=15000000)`（你已验证的初始化方式，与 camera_preview.py 一致）
  - 摄像头 GC0328 靠 `sensor.reset()` 自动识别
  - `sensor.set_windowing((224, 224))` 裁成模型输入尺寸

## 踩坑预告（基于官方文档 + 本仓库历史）

1. **`kpu.load(0x300000)` 失败**：99% 是模型没烧录到正确地址，或烧固件时把模型区擦了。先确认第 1 步成功。
2. **OOM**：模型 4.2 MiB 吃内存，务必先做第 2 步缩小 GC 堆。这是本仓库坑 6 的同类问题（但这次是 GC 堆要主动调小，不是系统堆被 main.py 吃光）。
3. **屏幕方向不对**：调整 `lcd.rotation()` 或脚本里的 `SENSOR_HMIRROR` / `SENSOR_VFLIP`。
4. **窗口裁剪失败**：若 GC0328 不支持 `set_windowing`，报错会提示，届时去掉该行、改用整帧（但识别会偏）。

## 后续方向（跑通本项后）

- 20 类目标检测（yolo2，画框，`yolov2_20class.py`）
- 人脸检测 / 识别（`face_find` / `face_recognization`）
- 二维码识别（`demo_scan_qr_code.py`）

以上均在同仓库 `MaixPy-v1_scripts/machine_vision/` 下，已有官方脚本。
