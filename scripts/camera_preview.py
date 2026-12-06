# -*- coding: utf-8 -*-
"""
K210 MaixPy 屏幕 + 摄像头预览测试脚本

用途：点亮 LCD 屏幕，并实时预览摄像头画面，用于验证这两块外设是否正常。

注意：
- 屏幕型号和摄像头型号需要根据你的实际硬件调整（见下方「配置区」）。
- 本脚本默认按你的硬件配置：Sipeed 2.4 寸 ST7789V 屏 (320x240) + GC0328 摄像头。
- 跑不通时，脚本会打印明确的排查提示，按提示改配置即可。

运行方式（三选一）：
1. MaixPy IDE 打开此文件，点「运行」。
2. 串口 REPL 粘贴运行。
3. 存为 /sd/main.py 或 /flash/main.py 自动运行。
"""

import sensor
import image
import lcd
import time

# ============ 配置区（按你的硬件改这里） ============

# --- 屏幕配置 ---
# 你的屏幕：Sipeed 2.4 寸 LCD（KD024C-4 同款），驱动 ST7789V，分辨率 320x240
# 正确初始化：lcd.init(type=1, freq=15000000)
# 参数 type 对照（以 MaixPy 固件为准）：
#   type=0 : 无 / 默认
#   type=1 : 2.4 寸 ST7789V 屏（320x240，你用的这块）
#   type=2 : 2.8 寸 ST7789V 屏（320x240，不同方向）
LCD_TYPE = 1          # 1 = 2.4 寸 ST7789V（你的屏）
LCD_FREQ = 15000000   # 屏幕时钟，单位 Hz

# --- 摄像头配置 ---
# 你的摄像头：GC0328（实测 sensor.reset() 后固件自动识别 id=0x9d, find gc0328）
# 注意：本固件（MaixPy v0.6.2-minimum）的 sensor 模块没有 GC0328 型号常量，
#      但 sensor.reset() 会自动探测并识别 GC0328，因此无需（也不能）显式指定型号。
#      dir(sensor) 里只有 OV2640/OV7725/OV9650 三个型号常量，仅供其它摄像头参考。

# --- 分辨率 / 格式 ---
# 摄像头采集分辨率用 QVGA (320x240)，显示时缩放到屏幕
CAMERA_FRAMESIZE = sensor.QVGA
PIXFORMAT = sensor.RGB565

# ============ 以下一般不需要改 ============

def main():
    # 1. 初始化屏幕
    try:
        if LCD_TYPE == 0:
            lcd.init(freq=LCD_FREQ)
        else:
            lcd.init(type=LCD_TYPE, freq=LCD_FREQ)
        # 2.4 寸 ST7789V 屏需要设置方向（YX_RLDU 为横屏）
        lcd.direction(lcd.YX_RLDU)
        print("[OK] 屏幕初始化成功: %dx%d" % (lcd.width(), lcd.height()))
    except Exception as e:
        print("[FAIL] 屏幕初始化失败: %s" % e)
        print("  排查提示：")
        print("  1. 检查屏幕型号，修改配置区的 LCD_TYPE")
        print("  2. 2.4寸 ST7789V 用 type=1, 2.8寸用 type=2")
        print("  3. 确认屏幕排线插对接口、插到位")
        raise

    lcd.clear(lcd.BLACK)
    lcd.draw_string(10, 10, "LCD OK", lcd.WHITE, lcd.BLACK)
    print("[OK] 屏幕已点亮，显示 'LCD OK'")

    # 2. 初始化摄像头
    try:
        sensor.reset()
        sensor.set_pixformat(PIXFORMAT)
        sensor.set_framesize(CAMERA_FRAMESIZE)
        sensor.skip_frames(10)  # 跳过前几帧，等摄像头稳定
        print("[OK] 摄像头初始化成功")
    except Exception as e:
        print("[FAIL] 摄像头初始化失败: %s" % e)
        print("  排查提示：")
        print("  1. 检查摄像头排线插对接口（DVP 口）、金手指方向正确")
        print("  2. 确认摄像头型号（GC0328 靠自动识别，无需配置）")
        print("  3. 若屏幕能亮但摄像头失败，多半是摄像头接线或供电问题")
        raise

    # 3. 实时预览循环
    print("[INFO] 开始摄像头预览，按 Ctrl+C 或复位退出")
    lcd.clear(lcd.BLACK)

    while True:
        img = sensor.snapshot()          # 抓一帧
        lcd.display(img)                 # 显示到屏幕
        # 可选：在画面角落画个帧率标记，便于观察
        # img.draw_string(0, 0, "preview", color=(255,0,0))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断，退出预览")
    except Exception as e:
        print("[ERROR] 运行异常: %s" % e)
