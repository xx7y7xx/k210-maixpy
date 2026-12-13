# 操作清单：1000 类物体分类部署

日期：2026-12-13

按顺序勾选执行。所有命令在仓库根目录 `/Users/chenyang/source/xx7y7xx/k210-maixpy` 下运行。

前置条件（先确认）：
- [ ] 已创建虚拟环境并装好 kflash（`python3 -m venv .venv-k210 && .venv-k210/bin/pip install -r requirements.txt`）
- [ ] 板子 USB 已连接，串口 `/dev/cu.usbserial-00320000000` 存在
- [ ] 模型已下载：`firmware/mobilenet_0x300000.kfpkg`（✅ 已就位）

---

## 阶段一：烧录模型到 Flash 0x300000

- [ ] **1. 板子进 ISP 模式**（关键时序，见 flashing.md 坑 2）

  ```
  拔 USB → 按住 BOOT → 插 USB → 松开 BOOT
  ```

- [ ] **2. 烧录模型**

  ```bash
  .venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio \
    firmware/mobilenet_0x300000.kfpkg
  ```

  > `.kfpkg` 内含地址偏移信息，kflash 会自动把模型落到 Flash 0x300000。
  > 烧录会擦除 Flash，**main.py 也会被清掉**，所以阶段三要重新上传。
  > 若卡在 9.1% 或 `Greeting fail`，断电重试（详见 flashing.md 坑 2）。可加 `-S` 慢速模式。

---

## 阶段二：缩小 GC 堆（给模型腾内存）

- [ ] **3. 打开串口 REPL**

  ```bash
  .venv-k210/bin/python scripts/read_serial.py /dev/cu.usbserial-00320000000
  ```

  看到 `>>>` 提示符即成功。

- [ ] **4. 在 REPL 里粘贴执行**（执行后板子自动重启）

  ```python
  from Maix import utils
  import machine

  utils.gc_heap_size(256*1024)
  machine.reset()
  ```

  > 这一步改的是固件运行参数，重启后永久生效，之后跑别的项目如需要可改回
  > `utils.gc_heap_size(512*1024)`。

---

## 阶段三：上传脚本 + 标签

- [ ] **5. 上传 main.py**

  用 MaixPy IDE「保存到设备」把 `scripts/classifier_1000.py` 存成板子 `/flash/main.py`
  （IDE 方式可保留中文注释；串口逐行 write 会丢中文但逻辑完整）。

- [ ] **6. 上传 labels.txt**

  用同样方式把 `scripts/labels.txt` 上传到 `/flash/labels.txt`（与 main.py 同目录）。

- [ ] **7. 复位（RST）**，板子上电自动运行 main.py。

---

## 阶段四：验证

- [ ] **8. 观察屏幕**，应显示：

  ```
  0.9234
  goldfish, Carassius auratus
  t:45ms
  ```

  第一行置信度（0~1），第二行类别名，第三行单帧推理耗时。

- [ ] **9. 对准不同物体**，确认类别名随物体变化。

---

## 失败排查速查

| 现象 | 原因 | 处理 |
|------|------|------|
| `kpu.load` 报错 / 找不到模型 | 模型没烧到 0x300000，或烧模型时被覆盖 | 重做阶段一 |
| `Out of memory` | GC 堆没调小 | 重做阶段二 |
| 屏幕方向不对 | 摄像头/屏安装方向 | 调 `classifier_1000.py` 里的 `SENSOR_HMIRROR` / `SENSOR_VFLIP` / `lcd.rotation()` |
| `set_windowing` 报错 | GC0328 不支持窗口裁剪 | 去掉该行（改用整帧，识别会偏） |
| 屏幕黑屏无输出 | main.py 没上传成功，或脚本异常 | 用 REPL 手动跑 `import` 看报错 |

详细说明见 [docs/classifier-1000.md](classifier-1000.md)。
