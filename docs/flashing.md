# 烧录过程与踩坑记录

日期：2026-12-06

## 环境

- macOS（darwin）
- Python 3.13.12（独立 venv）
- kflash 1.1.6（`pip install kflash`，依赖 pyserial 3.5 + pyelftools 0.33）
- 固件：MaixPy v0.6.3（`maixpy_v0.6.3_2_gd8901fd22.bin`，2.0 MB）

## 烧录参数

```bash
kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio firmware/maixpy_default.bin
```

参数说明：

| 参数 | 值 | 含义 |
|------|-----|------|
| `-p` | `/dev/cu.usbserial-00320000000` | K210 的 ISP 串口 |
| `-b` | `115200` | 烧录波特率（慢但稳） |
| `-f` | `1` | SPI Flash 类型：`0`=SPI3，`1`=SPI0（M1 模组是 SPI0） |
| `-i` | `qio` | IO 模式：QIO（四线 SPI） |

烧录时 kflash 会自动检测板子类型，识别为 `goE/kd233/bit_mic`。

## 关键结论

1. **K210 的 ISP 串口和调试串口是同一个**（`00000` 口），不是分开的两个。
2. **`00001` 口不是 K210**，烧录/调试都不要用。
3. M1 模组 SPI Flash 配置是 **SPI0 + QIO**（`-f 1 -i qio`）。

## 踩坑记录

### 坑 1：`cat` 读串口全是 0 字节

**现象**：用 `cat /dev/cu.usbserial-00320000000` 读串口，无论复位、发回车、换波特率，都是 0 字节。

**原因**：K210 的复位和 REPL 触发依赖 **DTR/RTS 信号线**。`cat` 不会操作这些信号线，所以 K210 一直不输出。需要用 pyserial 正确处理信号线（`rts` 拉高再拉低模拟复位）。

**解决**：用 Python + pyserial 读取，脚本见 `scripts/read_serial.py`。

### 坑 2：进 ISP 模式时序

**现象**：「按住 BOOT + 点 RST + 松开 BOOT」有时进不去 ISP 模式，kflash 一直报 `Greeting fail`。

**原因**：K210 若卡在异常状态（如上次烧录中断、半 ISP 状态），按键复位无法干净地重新进 ISP。

**解决**：用「彻底断电」时序最可靠：
1. 拔掉 USB
2. 按住 BOOT 键不放
3. 插回 USB（K210 上电瞬间 BOOT 拉低 → 直接进 ISP）
4. 松开 BOOT

### 坑 3：kflash 必须在串口设备存在时才启动

**现象**：先启动 kflash 再插 USB，报 `could not open port ... No such file or directory`。

**原因**：kflash 启动时就要能打开串口，不能「先启动等设备出现」。

**解决**：先插 USB（串口设备出现），再启动 kflash。

### 坑 4：kflash 静默退出（沙箱环境）

**现象**：kflash 走到 `Selected Flash: On-Board` 后进程静默退出，无报错。

**原因**：在受限 shell 中用 `&` 后台跑，进程会随会话结束被回收。

**解决**：烧录这种长任务要用真正的后台任务（`run_in_background`）运行，让 kflash 持续存活等待握手。

### 坑 5：MaixPy 最新版不支持 K210

**现象**：MaixPy GitHub 最新 release（v4.x）只有 `maixcam` / `maixcam-pro` 的 `.img.xz`，没有 K210 固件。

**原因**：MaixPy 从 v4 开始全面转向 MaixCAM（玄铁 C906），**K210 用的是老的 v0.x 系列**，最新到 v0.6.3。

**解决**：从 Sipeed 下载站 `dl.sipeed.com` 拿 K210 专用固件。下载站是 SPA，直链走 `/file/download?path=...`，文件列表走 `/_api/list?path=...`。

## 验证结果

烧录完成后，通过串口实测：

```
>>> import sys
>>> sys.implementation
(name='micropython', version=(0, 6, 3))
>>> print('HELLO K210')
HELLO K210
```

MaixPy v0.6.3 正常运行，REPL 交互通畅。

## 待办 / 后续

- [ ] 板载 ESP32-WROOM-32 尚未刷固件（esptool 待装）
- [ ] 可写 GPIO / KPU 测试脚本验证硬件外设
