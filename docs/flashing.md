# 烧录过程与踩坑记录

日期：2026-12-06

## 环境

- macOS（darwin）
- Python 3.13.12（独立 venv）
- kflash 1.1.6（`pip install kflash`，依赖 pyserial 3.5 + pyelftools 0.33）
- 固件：MaixPy v0.6.2-minimum（`maixpy_v0.6.3_2_gd8901fd22_minimum.bin`，0.7 MB，实际烧录版本）
  - 另存有 default 版（`maixpy_default.bin`，2.0 MB，含更多模块但内存配置相同）

> 注：目录名虽为 `maixpy_v0.6.3_2`，但启动 banner 显示实际版本是 `MicroPython v0.6.2-89-gd8901fd22`。以启动 banner 为准。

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
| `-i` | `qio` | IO 模式：QIO（四线 SPI，40 Mbps） |
| `-S` | — | 慢速模式，全程 115200，避免高波特率切换（卡死时用） |
| `-e` | — | 全片擦除（chip erase），清掉坏 main.py 等残留，见坑 6 |
| `-n` | — | 关闭 ANSI 颜色，避免日志乱码 |

烧录时 kflash 会自动检测板子类型，识别为 `goE/kd233/bit_mic`。

## USB 设备信息

| 项目 | 值 |
|------|-----|
| 产品名 | **Sipeed-Debug** |
| 厂商 | **Kongou Hikari**（Sipeed 的 USB 厂商别名） |
| USB Vendor ID | `0x0403`（FTDI） |
| USB Product ID | `0x6010` |
| 序列号 | `0032000000` |

两个串口来自**单颗 FTDI FT2232 双串口芯片**（不是两颗独立芯片），`00000` / `00001` 是芯片内部两个通道。

## 关键结论

1. **K210 的 ISP 串口和调试串口是同一个**（`00000` 口），不是分开的两个。
2. **`00001` 口不是 K210**，烧录/调试都不要用。
3. M1 模组 SPI Flash 配置是 **SPI0 + QIO**（`-f 1 -i qio`）。
4. **K210 的 ISP 引脚固定**（Sipeed 官方 Wiki）：
   - `BOOT = IO_16`（拉低进 ISP，拉高从 Flash 启动）
   - `ISP_RX = IO_4`、`ISP_TX = IO_5`
   - ISP 串口波特率 **115200, 8N1**
5. M1 是**纯模组**，无板载 USB 转串口——FTDI 双串口由底板（Dock）提供。

## 外设识别结果

| 外设 | 型号 | 关键参数 | 验证方式 |
|------|------|----------|----------|
| 屏幕 | ST7789V 2.4 寸 | 320×240，`lcd.init(type=1, freq=15000000)` | `lcd.width()/height()` 返回 320×240 |
| 摄像头 | **GC0328** | `sensor id = 0x9d`，靠 `sensor.reset()` 自动识别 | 启动日志 `find gc0328` |

注意：`dir(sensor)` 里**没有 GC0328 型号常量**（只有 OV2640/OV7725/OV9650），所以不能用 `sensor.GC0328` 显式指定，只能靠 `sensor.reset()` 自动探测。

## 踩坑记录

### 坑 1：`cat` 读串口全是 0 字节

**现象**：用 `cat /dev/cu.usbserial-00320000000` 读串口，无论复位、发回车、换波特率，都是 0 字节。

**原因**：K210 的复位和 REPL 触发依赖 **DTR/RTS 信号线**。`cat` 不会操作这些信号线，所以 K210 一直不输出。需要用 pyserial 正确处理信号线（`rts` 拉高再拉低模拟复位）。

**解决**：用 Python + pyserial 读取，脚本见 `scripts/read_serial.py`。

### 坑 2：进 ISP 模式时序 + 烧录卡 9.1%

**现象**：「按住 BOOT + 点 RST + 松开 BOOT」有时进不去 ISP 模式，kflash 一直报 `Greeting fail`；即使握手成功，烧录也会卡在 9.1% 不动。

**原因**：K210 若卡在异常状态（如上次烧录中断、半 ISP 状态、stub 状态残留），按键复位无法干净地重新进 ISP，stub 加载到一半就卡住。

**解决**：用「彻底断电」时序最可靠：
1. 拔掉 USB
2. 按住 BOOT 键不放
3. 插回 USB（K210 上电瞬间 BOOT 拉低 → 直接进 ISP）
4. 松开 BOOT

若一次仍失败，配合「彻底断电 + 循环重试」：断电重启后反复尝试，直到 kflash 握手成功且烧录跑过 9.1% 这个卡点。stub 状态残留时，单次重试往往不够，需要完整断电让 K210 回到干净的上电初始态。

### 坑 3：kflash 必须在串口设备存在时才启动

**现象**：先启动 kflash 再插 USB，报 `could not open port ... No such file or directory`。

**原因**：kflash 启动时就要能打开串口，不能「先启动等设备出现」。

**解决**：先插 USB（串口设备出现），再启动 kflash。

### 坑 4：kflash 静默退出 / 卡在「Selected Flash」（沙箱环境 + 高波特率切换）

**现象**：kflash 走到 `Selected Flash: On-Board` 后进程静默退出，无报错；或者卡在这一步不推进。

**原因**（两层）：
1. 在受限 shell 中用 `&` 后台跑，进程会随会话结束被回收。
2. kflash 检测到 Flash 后、准备擦除时会**尝试切换到高波特率**（默认 1500000+）重新打开串口，这个切换在沙箱环境下容易静默失败。

**解决**：
1. 烧录这种长任务要用真正的后台任务（`run_in_background`）运行，让 kflash 持续存活等待握手。
2. 加 `-S`（Slow 慢速模式）强制全程用 115200 低波特率，避免高波特率切换——这是「慢但稳」的救星。

### 坑 5：MaixPy 最新版不支持 K210

**现象**：MaixPy GitHub 最新 release（v4.x）只有 `maixcam` / `maixcam-pro` 的 `.img.xz`，没有 K210 固件。

**原因**：MaixPy 从 v4 开始全面转向 MaixCAM（玄铁 C906），**K210 用的是老的 v0.x 系列**，最新到 v0.6.3。

**解决**：从 Sipeed 下载站 `dl.sipeed.com` 拿 K210 专用固件。下载站是 SPA，直链走 `/file/download?path=...`，文件列表走 `/_api/list?path=...`。

### 坑 6：`Out of memory` 死锁（最重要的坑）

**现象**：`sensor.reset()`、`open()`、`import os`、甚至 `print` 全部报 `SYSCALL: Out of memory`，板子陷入死锁，REPL 完全无法交互。

**误判过程**：一开始以为是 GC 堆太小（`gc.mem_free()` 显示约 500KB），尝试换 minimum 固件，但 default 和 minimum 的 GC 堆都是 512KB，换固件没用。

**真正根因**：flash 里残留了一个**开机自动运行的 `main.py`**（固件自带的出厂自检程序），它第 6 行做的大内存操作把**系统堆（SYSCALL 层，管固件/摄像头 buffer/LCD/文件系统）**吃光了。注意区别：
- **GC 堆**（512KB）：管 Python 变量，`gc.mem_free()` 显示这个，它不是瓶颈。
- **系统堆（SYSCALL 层）**：`sensor.reset()` 等 C 层操作用的内存，报 OOM 的是这里。

main.py 开机吃光系统堆 → 任何操作都 OOM → 连删 main.py 都做不到（`open` 也 OOM），陷入死循环。

**解决**：全片擦除 Flash（`kflash -e`）清掉坏 main.py，再烧干净固件：

```bash
kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio -e firmware/maixpy_minimum.bin
```

`-e` 会先全片擦除（含坏 main.py）再烧固件，一步到位。擦除后内存立刻恢复，`sensor.reset()` 一次通过。

> 关键教训：**换固件解决不了内存问题**，因为 default/minimum 的 GC 堆一样大。真正的元凶是 flash 里残留的坏 main.py。

## 验证结果

擦除 + 烧录完成后，通过串口实测完整链路：

```
>>> sensor.reset()
[MAIXPY]: sensor id = 9d
[MAIXPY]: find gc0328            # 摄像头 GC0328 识别成功
>>> sensor.set_framesize(sensor.QVGA)
>>> img = sensor.snapshot()
>>> print(img.width(), img.height())
320 240                          # 采集 320×240 成功
>>> lcd.display(img)             # 显示到屏幕成功
```

屏幕（ST7789V）和摄像头（GC0328）均正常工作。

## 部署方式（把脚本存成 main.py 自动运行）

要把脚本（如 `scripts/camera_preview.py`）做成「上电自动运行」，需写入板子的 `/flash/main.py`。

### 方式一：通过串口 REPL 写入（脚本自动化）

用 pyserial 打开串口，通过 REPL 的 `open('main.py','w')` + 逐行 `f.write()` 写入。关键注意点：

**中文会丢失**。串口 REPL 传输时，`f.write('中文...')` 里的多字节 UTF-8 中文会被吞掉（变成空字符串）。代码逻辑（英文部分）完整，功能正常，但中文注释和中文 `print` 字符串会丢失，可读性差。

- 若只追求功能：串口写入即可（代码逻辑 100% 完整）。
- 若追求保留中文：见方式二。

写入后复位（RST），板子会自动运行 `main.py`。若脚本含 `while True` 循环（如实时预览），复位后会直接进入循环，不再停在 REPL 提示符。

### 方式二：MaixPy IDE 上传（保留中文）

MaixPy IDE 走文件传输协议（非 REPL 逐行 write），能完整保留中文。适合需要干净、带注释的 main.py 的场景。操作：IDE 打开脚本 → 工具 → 保存到设备（或直接点「运行」，IDE 会临时上传执行）。

### 相关脚本

- `scripts/camera_preview.py`：屏幕 + 摄像头实时预览（ST7789V type=1 + GC0328 自动识别）
- `scripts/read_serial.py`：串口读取工具（正确处理 DTR/RTS 信号线）
- `scripts/flash.sh`：一键烧录脚本

完整时间线见 [worklog/README.md](worklog/README.md)。

## 待办 / 后续

- [ ] 板载 ESP32-WROOM-32 尚未刷固件（esptool 待装）
- [ ] 可写 GPIO / KPU 测试脚本验证硬件外设
