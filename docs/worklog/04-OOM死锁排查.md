# 04 — OOM 死锁排查

> 本次 session 最难的问题，独立成篇。完整记录诊断链，包括**走错的弯路**。

## 现象

屏幕和摄像头都识别了，但一运行 `sensor.reset()` 就报错，板子逐渐陷入死锁：

```
E (477618425) SYSCALL: Out of memory
Traceback (most recent call last):
  File "main.py", line 1, in <module>
  File "<string>", line 6, in <module>
OSError: [Errno 12] ENOMEM
```

最严重时，`open()`、`import os`、甚至 `print('alive')` 全部报 `SYSCALL: Out of memory`，REPL 彻底卡死，完全无法交互。

## 完整诊断链（含走错的弯路）

### 第 1 步：误判为「GC 堆太小」

启动 banner 显示：
```
[MaixPy] gc heap=0x80300180-0x80380180(524288)   # GC 堆只有 512KB
```

当时推断：一帧 QVGA RGB565 = 320×240×2 = 150KB，屏幕 buffer + 摄像头 buffer 叠加，512KB 堆会爆。**结论：换 minimum 固件拿更大内存。**

### 第 2 步：换 minimum 固件，发现没用

烧了 minimum 固件，`gc.mem_free()` 显示还是约 500KB，`sensor.reset()` 还是 ENOMEM。启动 banner 的 `gc heap` 也是 524288（512KB）——**default 和 minimum 的 GC 堆一样大，换固件没用**。

### 第 3 步：想到「动态调大 GC 堆」

搜索结果提示 MaixPy 的 GC 堆可以运行时调：
```python
from Maix import utils
utils.gc_heap_size(1024*1024)   # 调大到 1MiB
machine.reset()
```
但这个方向也没走通——因为真正的问题不在 GC 堆。

### 第 4 步：定位真正根因 —— 系统堆（SYSCALL 层）

关键转折：`open('main.py')` 也报 SYSCALL OOM，这暴露了真正的问题。区分两类堆：

| 堆类型 | 大小 | 管什么 | 表现 |
|--------|------|--------|------|
| GC 堆 | 512KB | Python 变量 | `gc.mem_free()` 显示这个，**还有 500KB 空闲，不是瓶颈** |
| 系统堆（SYSCALL 层） | — | 固件、摄像头 buffer、文件系统、LCD buffer 等 C 层内存 | **报 `SYSCALL: Out of memory` 的是这里** |

`open()` 报 OOM 说明文件系统需要的内存都拿不到——**系统堆被榨干了**。

### 第 5 步：找到元凶 —— 坏掉的 main.py

启动 banner 的 `File "main.py", line 1` → 第 6 行 ENOMEM 揭示了真相：**flash 里残留了一个开机自动运行的 `main.py`**，它第 6 行做的大内存操作（很可能是 `sensor.reset()` 或屏幕 init）把系统堆耗尽。

**main.py 的来源**：不是我主动写的，最可能是之前 REPL 测试时粘贴的代码被 MaixPy 某种机制落盘成了 main.py，或者是更早烧录残留的。

**死锁机制**：
```
坏 main.py 开机自动跑 → 第 6 行吃光系统堆 → 任何操作都 OOM
→ 连删 main.py 都做不到（open 也 OOM）→ 死循环
```

## 解决

全片擦除 Flash（`kflash -e`）清掉坏 main.py，再烧干净固件，一步到位：

```bash
kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio -e firmware/maixpy_minimum.bin
```

`-e` 会先全片擦除（含坏 main.py）再烧固件。擦除过程日志显示 `Erasing flash...` 出现 22 次（chip erase 逐块擦，比写入慢得多），最终：

```
[INFO] Success, ISP stub tells us that the flash has been erased
[INFO] Flash mode: QIO, ... 40 Mbps
Programming BIN: 100.0%
[INFO] Rebooting...
```

擦除后内存立刻恢复，`sensor.reset()` 一次通过（`sensor id = 9d`, `find gc0328`）。

## 关键教训

1. **换固件解决不了内存问题**——default/minimum 的 GC 堆一样大（512KB）。
2. **排查 OOM 要先分清是 GC 堆还是系统堆**。`gc.mem_free()` 只显示 GC 堆，而 `sensor.reset()` / `open()` 报的 SYSCALL OOM 是系统堆，两者是不同层的内存。
3. **坏 main.py 才是元凶**，不是内存配置本身。正常 K210 跑摄像头+LCD 完全够（官方入门例程）。
4. **陷入 OOM 死锁后，REPL 无法自愈**（连 open/print 都 OOM），唯一的出路是全片擦除 Flash。
