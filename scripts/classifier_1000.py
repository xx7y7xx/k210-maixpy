# -*- coding: utf-8 -*-
"""
K210 1000 类物体分类器（Mobilenet V1）

用途：摄像头对准物体，KPU 本地推理识别属于 1000 类中的哪一类，屏幕实时显示
类别名 + 置信度 + 单帧推理耗时。

来源：Sipeed 官方脚本 MaixPy-v1_scripts/machine_vision/mobilenet_1000_class/
      mobilenetv1_1000class.py（已按你的硬件微调屏幕/摄像头初始化）。

前提（三者缺一不可）：
1. 固件：MaixPy v0.6.2 minimum（你已烧录）
2. 模型：mobilenet_0x300000.kfpkg 已烧录到 Flash 地址 0x300000
3. labels.txt 已上传到板子文件系统（与 main.py 同目录）

运行方式（三选一）：
1. 存为 /flash/main.py 上电自动运行
2. MaixPy IDE 打开运行
3. 串口 REPL 粘贴运行
"""

import sensor
import image
import lcd
import time
import KPU as kpu
import gc
import sys


# ============ 配置区（按你的硬件改这里） ============

# 模型在 Flash 中的地址（mobilenet_0x300000.kfpkg 烧录到 0x300000）
# 若改放 SD 卡，可改为 "/sd/m.kmodel"
MODEL_ADDR = 0x300000

# 标签文件（与 main.py 同目录，放 /flash 或 /sd）
LABELS_FILE = "labels.txt"

# --- 屏幕配置 ---
# 你的屏幕：Sipeed 2.4 寸 ST7789V（320x240），type=1
LCD_TYPE = 1
LCD_FREQ = 15000000

# --- 摄像头配置 ---
# GC0328，靠 sensor.reset() 自动识别（本固件无 GC0328 型号常量）
# 镜像/翻转：根据摄像头实际安装方向调整
SENSOR_HMIRROR = False   # 水平镜像
SENSOR_VFLIP = False     # 垂直翻转


# ============ 以下一般不需要改 ============

def main():
    gc.collect()

    # 1. 初始化摄像头
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QVGA)        # 320x240
    sensor.set_windowing((224, 224))         # 裁成模型输入尺寸
    sensor.set_hmirror(SENSOR_HMIRROR)
    sensor.set_vflip(SENSOR_VFLIP)
    sensor.run(1)

    # 2. 初始化屏幕（按你已验证的方式）
    if LCD_TYPE == 0:
        lcd.init(freq=LCD_FREQ)
    else:
        lcd.init(type=LCD_TYPE, freq=LCD_FREQ)
    lcd.rotation(0)
    lcd.clear(lcd.WHITE)

    # 3. 读取标签
    try:
        with open(LABELS_FILE, "r") as f:
            labels = f.readlines()
    except Exception:
        sys.print_exception(Exception("labels.txt 未找到，请先上传 labels.txt 到板子"))
        raise

    # 4. 加载模型
    task = kpu.load(MODEL_ADDR)

    try:
        while True:
            img = sensor.snapshot()
            t = time.ticks_ms()
            fmap = kpu.forward(task, img)      # 推理，返回 1000 维特征向量
            t = time.ticks_ms() - t
            plist = fmap[:]
            pmax = max(plist)
            max_index = plist.index(pmax)
            # 显示：置信度 + 类别名 + 单帧耗时
            img.draw_string(0, 0, "%.2f\n%s" % (pmax, labels[max_index].strip()),
                            scale=2, color=(255, 0, 0))
            img.draw_string(0, 200, "t:%dms" % t, scale=2, color=(255, 0, 0))
            lcd.display(img)
    except Exception as e:
        sys.print_exception(e)
    finally:
        kpu.deinit(task)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
    except Exception as e:
        sys.print_exception(e)
    finally:
        gc.collect()
