# k210-maixpy

Sipeed M1 (K210) + ESP32-WROOM-32（Maixduino 底板）开发板的 MaixPy 固件烧录记录、工具与测试脚本。

> 目标：点亮屏幕 + 摄像头实时预览，并完整记录整个探索过程（含踩坑），方便日后复现和复用。

## 硬件

| 组件 | 型号 |
|------|------|
| AI 主控 | Sipeed M1 模组（嘉楠 K210，RISC-V 双核 + KPU） |
| 无线模块 | ESP32-WROOM-32 |
| 底板 | Maixduino（板载 BOOT / RST 按键） |
| 屏幕 | Sipeed 2.4 寸 LCD（ST7789V，320×240） |
| 摄像头 | GC0328（DVP 接口，靠自动识别） |
| USB 转串口 | FTDI FT2232（双串口，Sipeed-Debug） |

板背丝印：`ZV-SP-H-GA4.4 Sipeed024-H2441`。

### USB 设备信息

| 项目 | 值 |
|------|-----|
| 产品名 | Sipeed-Debug |
| 厂商 | Kongou Hikari（Sipeed 的 USB 厂商别名） |
| USB Vendor ID | `0x0403`（FTDI） |
| USB Product ID | `0x6010` |
| 序列号 | `0032000000` |

两个串口来自**单颗 FTDI FT2232 双串口芯片**（不是两颗独立芯片），`00000` / `00001` 是芯片内部两个通道。

### K210 ISP 引脚（Sipeed 官方定义）

| 引脚 | 功能 |
|------|------|
| `BOOT` | `IO_16`（拉低进 ISP 模式，拉高从 Flash 启动） |
| `ISP_RX` | `IO_4` |
| `ISP_TX` | `IO_5` |
| 波特率 | **115200, 8N1** |

> M1 是**纯模组**（邮票孔封装），无板载 USB 转串口——FTDI 双串口由底板（Dock）提供。

### 串口映射（重要）

| 串口设备 | 用途 |
|----------|------|
| `/dev/cu.usbserial-00320000000` | **K210 的 ISP + 调试串口**（烧录和 MaixPy REPL 都走这里） |
| `/dev/cu.usbserial-00320000001` | 另一路 FTDI 串口（非 K210） |

波特率：**115200**

> 注意：K210 的 ISP 串口和调试串口**复用同一路**（Maixduino 硬件设计）。烧录走 ISP 模式，正常运行时同一个口输出 MaixPy REPL。

## 目录结构

```
k210-maixpy/
├── README.md              # 项目总览（本文）
├── requirements.txt       # Python 依赖
├── .gitignore
├── docs/
│   ├── flashing.md        # 烧录过程与踩坑记录（6 个坑）
│   ├── classifier-1000.md # 1000 类物体分类（首个 KPU AI 视觉项目）
│   └── worklog/           # 本次会话按 task 拆分的工作记录
│       ├── README.md        # 任务索引
│       ├── 01-硬件识别与串口定位.md
│       ├── 02-工具安装与固件烧录.md
│       ├── 03-屏幕摄像头点亮.md
│       ├── 04-OOM死锁排查.md
│       └── 05-部署实时流与建仓库.md
├── firmware/
│   ├── maixpy_default.bin   # v0.6.3 default（2.0 MB）
│   ├── maixpy_minimum.bin   # v0.6.2 minimum（0.7 MB，实际烧录）
│   └── mobilenet_0x300000.kfpkg  # 1000 类物体分类模型（3.6 MB，烧到 Flash 0x300000）
└── scripts/
    ├── camera_preview.py    # 屏幕 + 摄像头实时预览
    ├── classifier_1000.py   # 1000 类物体分类（需模型 + labels.txt）
    ├── labels.txt           # 1000 类标签（ImageNet，随脚本上传板子）
    ├── flash.sh             # 一键烧录脚本
    └── read_serial.py       # 串口读取工具（处理 DTR/RTS）
```

## 当前状态

- ✅ K210 已烧 MaixPy v0.6.2-minimum 固件
- ✅ 屏幕（ST7789V）正常点亮
- ✅ 摄像头（GC0328）实时预览跑通
- ✅ `/flash/main.py` 已部署，上电自动运行实时视频流
- ⬜ 1000 类物体分类（首个 KPU AI 项目）：脚本已备好，待烧模型 + 上传 labels.txt，见 [docs/classifier-1000.md](docs/classifier-1000.md)
- ⬜ 板载 ESP32-WROOM-32 尚未刷固件（esptool 待装）

## 快速开始

### 1. 安装烧录工具

```bash
python3 -m venv .venv-k210
.venv-k210/bin/pip install -r requirements.txt
```

### 2. 烧录 MaixPy 固件

```bash
# 进入 ISP 模式：拔 USB → 按住 BOOT → 插 USB → 松开 BOOT
# 然后执行：
.venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio firmware/maixpy_minimum.bin
```

或直接用封装好的脚本：

```bash
bash scripts/flash.sh firmware/maixpy_minimum.bin
```

### 3. 验证

```bash
.venv-k210/bin/python scripts/read_serial.py /dev/cu.usbserial-00320000000
```

看到 `>>>` 提示符即成功，可交互运行 MicroPython。

### 4. 部署实时预览（上电自动运行）

把 `scripts/camera_preview.py` 存成板子的 `/flash/main.py`（用 MaixPy IDE「保存到设备」可保留中文注释），复位后自动运行实时视频流。详见 [docs/flashing.md](docs/flashing.md) 的「部署方式」章节。

## 固件

当前固件：**MaixPy v0.6.2-minimum**（实际烧录版本；K210 系列最后维护版本，2024-06）

| 文件 | 大小 | MD5 | 说明 |
|------|------|-----|------|
| `firmware/maixpy_minimum.bin` | 717,952 字节 | `65ccebd4ad83a6ea7ff74496c1084424` | minimum 版，实际烧录 |
| `firmware/maixpy_default.bin` | 2,116,288 字节 | `d62f2a86848d8157d5034f0c1721b360` | default 版，含更多模块 |

> 注：两版 GC 堆大小相同（512KB）。目录名虽为 `maixpy_v0.6.3_2`，但启动 banner 显示实际版本是 `MicroPython v0.6.2-89-gd8901fd22`，以启动 banner 为准。

固件下载源：Sipeed 官方下载站 `dl.sipeed.com` → `MAIX/MaixPy/release/master/maixpy_v0.6.3_2_gd8901fd22/`

## 详细文档

- [烧录过程与踩坑记录](docs/flashing.md)
- [本次会话 Worklog（按 task 拆分）](docs/worklog/README.md)
