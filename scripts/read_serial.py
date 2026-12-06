#!/usr/bin/env python3
"""K210 MaixPy 串口读取工具。

正确处理 DTR/RTS 信号线（K210 复位和 REPL 触发依赖这些信号线，
直接用 cat 会读不到任何输出）。默认波特率 115200。

用法:
    python read_serial.py /dev/cu.usbserial-00320000000 [baud] [duration_seconds]
"""

import serial
import sys
import time


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    port = sys.argv[1]
    baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 8

    ser = serial.Serial(port, baud, timeout=1)
    # 拉高 RTS 再拉低，模拟一次复位，触发 K210 启动输出
    ser.dtr = False
    ser.rts = True
    time.sleep(0.1)
    ser.rts = False
    time.sleep(0.2)

    # 发回车触发 REPL 提示符
    ser.write(b"\r\n")

    deadline = time.time() + duration
    data = bytearray()
    while time.time() < deadline:
        chunk = ser.read(4096)
        if chunk:
            data.extend(chunk)
        else:
            time.sleep(0.05)

    ser.close()

    print(f"读到 {len(data)} 字节")
    if data:
        print(data.decode("utf-8", errors="replace"))
    else:
        print("(无输出)")


if __name__ == "__main__":
    main()
