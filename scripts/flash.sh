#!/usr/bin/env bash
# K210 MaixPy 一键烧录脚本
#
# 使用前：
#   1. 先让 K210 进入 ISP 模式：拔 USB → 按住 BOOT → 插 USB → 松开 BOOT
#   2. 确保已安装 kflash：python3 -m venv .venv-k210 && .venv-k210/bin/pip install kflash
#
# 用法：bash scripts/flash.sh [固件路径]

set -euo pipefail

PORT="${PORT:-/dev/cu.usbserial-00320000000}"
BAUD="${BAUD:-115200}"
FIRMWARE="${1:-firmware/maixpy_default.bin}"

VENV_PYTHON=".venv-k210/bin/python"
KFASH=".venv-k210/bin/kflash"

# 预检：venv 和 kflash 是否存在
if [ ! -x "$KFASH" ]; then
    echo "错误：未找到 kflash，请先安装："
    echo "  python3 -m venv .venv-k210"
    echo "  .venv-k210/bin/pip install kflash"
    exit 1
fi

# 预检：串口是否存在
if [ ! -e "$PORT" ]; then
    echo "错误：串口 $PORT 不存在。请检查 USB 连接。"
    echo "可用串口："
    ls /dev/cu.usbserial-* 2>/dev/null || echo "  (无)"
    exit 1
fi

# 预检：固件是否存在
if [ ! -f "$FIRMWARE" ]; then
    echo "错误：固件 $FIRMWARE 不存在。"
    exit 1
fi

echo "烧录配置："
echo "  串口   : $PORT"
echo "  波特率 : $BAUD"
echo "  固件   : $FIRMWARE ($(wc -c < "$FIRMWARE" | tr -d ' ') 字节)"
echo ""
echo "请确认 K210 已进入 ISP 模式（拔 USB → 按住 BOOT → 插 USB → 松开 BOOT）"
echo ""

# 烧录：SPI0 (-f 1) + QIO (-i qio)
"$KFASH" -p "$PORT" -b "$BAUD" -f 1 -i qio "$FIRMWARE"
