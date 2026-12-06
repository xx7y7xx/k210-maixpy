# k210-maixpy

Sipeed M1 (K210) + ESP32-WROOM-32（Maixduino 底板）开发板的 MaixPy 固件烧录记录、工具与测试脚本。

## 硬件

| 组件 | 型号 |
|------|------|
| AI 主控 | Sipeed M1 模组（嘉楠 K210，RISC-V 双核 + KPU） |
| 无线模块 | ESP32-WROOM-32 |
| 底板 | Maixduino（板载 BOOT / RST 按键） |
| USB 转串口 | FTDI FT2232（双串口，Sipeed-Debug） |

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
.venv-k210/bin/pip install kflash
```

### 2. 烧录 MaixPy 固件

```bash
# 进入 ISP 模式：拔 USB → 按住 BOOT → 插 USB → 松开 BOOT
# 然后执行：
.venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio firmware/maixpy_default.bin
```

或直接用封装好的脚本：

```bash
bash scripts/flash.sh
```

### 3. 验证

```bash
.venv-k210/bin/python scripts/read_serial.py /dev/cu.usbserial-00320000000
```

看到 `>>>` 提示符即成功，可交互运行 MicroPython。

## 固件

当前固件：**MaixPy v0.6.3**（K210 系列最后维护版本，2024-06）

| 文件 | 大小 | MD5 |
|------|------|-----|
| `firmware/maixpy_default.bin` | 2,116,288 字节 | `d62f2a86848d8157d5034f0c1721b360` |

固件下载源：Sipeed 官方下载站 `dl.sipeed.com` → `MAIX/MaixPy/release/master/maixpy_v0.6.3_2_gd8901fd22/`

## 详细文档

- [烧录过程与踩坑记录](docs/flashing.md)
