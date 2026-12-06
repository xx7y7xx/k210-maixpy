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

## 目录结构

```
k210-maixpy/
├── README.md              # 项目总览（本文）
├── requirements.txt       # Python 依赖
├── .gitignore
├── docs/
│   ├── flashing.md        # 烧录过程与踩坑记录（6 个坑）
│   └── worklog/           # 本次会话按 task 拆分的工作记录
│       ├── README.md        # 任务索引
│       ├── 01-硬件识别与串口定位.md
│       ├── 02-工具安装与固件烧录.md
│       ├── 03-屏幕摄像头点亮.md
│       ├── 04-OOM死锁排查.md
│       └── 05-部署实时流与建仓库.md
├── firmware/
│   ├── maixpy_default.bin   # v0.6.3 default（2.0 MB）
│   └── maixpy_minimum.bin   # v0.6.2 minimum（0.7 MB，实际烧录）
└── scripts/
    ├── camera_preview.py  # 屏幕 + 摄像头实时预览
    ├── flash.sh           # 一键烧录脚本
    └── read_serial.py     # 串口读取工具（处理 DTR/RTS）
```

## 当前状态

- ✅ K210 已烧 MaixPy v0.6.2-minimum 固件
- ✅ 屏幕（ST7789V）正常点亮
- ✅ 摄像头（GC0328）实时预览跑通
- ✅ `/flash/main.py` 已部署，上电自动运行实时视频流
- ⬜ 板载 ESP32-WROOM-32 尚未刷固件（esptool 待装）

## 串口映射（重要）

| 串口设备 | 用途 |
|----------|------|
| `/dev/cu.usbserial-00320000000` | **K210 的 ISP + 调试串口**（烧录和 MaixPy REPL 都走这里） |
| `/dev/cu.usbserial-00320000001` | 另一路 FTDI 串口（非 K210） |

波特率：**115200**

> 注意：K210 的 ISP 串口和调试串口**复用同一路**（Maixduino 硬件设计）。烧录走 ISP 模式，正常运行时同一个口输出 MaixPy REPL。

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
