# 人脸检测（KPU 首个跑通的 AI 视觉项目）

日期：2026-12-13

本仓库第一个真正跑通的 KPU AI 视觉项目。摄像头实时采集，KPU 本地推理，
框出检测到的目标（人脸等），屏幕实时显示。

> 这是「1000 类分类」失败后的替代方案，模型小、固件无压力、脚本带错误提示。

## 结论先行

| 项目 | 事实 |
|------|------|
| 模型 | `face_model_at_0x300000.kfpkg`（336,534 字节），含 `facedetect.kmodel` |
| 烧录地址 | Flash `0x00300000`（脚本 `kpu.load(0x300000)` 对应） |
| 官方脚本 | `face_find/demo_find_face.py`（`MaixPy-v1_scripts` 仓库） |
| 检测 API | `kpu.init_yolo2(task, 0.5, 0.3, 5, anchors)` + `kpu.run_yolo2(task, img)` |
| 模型大小 | 336KB，远小于 minimum 固件 3MB 上限，**不 OOM** |
| 屏幕 | 实时画面 + 检测方框 + `t:xxms` 耗时 |

## 为什么不用 1000 类分类了

1000 类分类模型 `mobilenet_0x300000.kfpkg` 是 **4.2MiB**，而 K210 跑 MaixPy minimum
固件时 **KPU 只能加载约 3MB 的模型**（官方 KPU 文档原话）。实测 `kpu.load(0x300000)`
报 `ValueError: kpu: load error:2006, ERR_NO_MEM: memory not enough`，白屏。

这不是「调 GC 堆」能解决的，是模型体积 > 固件 KPU 可用内存的硬限制。故改用 336KB 的
人脸检测模型。详见 [classifier-1000.md](classifier-1000.md) 的失败记录。

## 部署步骤（已完成）

1. 下载模型：`face_model_at_0x300000.kfpkg`（已存 `firmware/`，MD5 `5dd3dc7e0f85fb84c7fcec73caf591e2`）
2. 进 ISP 模式，kflash 烧录到 0x300000（41 秒完成）
3. 上传 `scripts/find_face.py` 存成 `/flash/main.py`
4. 复位，自动运行

## 关键点

- **人脸检测模型不需要缩小 GC 堆**（模型才 336KB），之前为 1000 类缩的 256KB GC 堆
  不影响它跑，也不建议为此改回。
- 脚本带 `lcd_show_except`：出错时会在屏幕显示红色错误文字，不再白屏无提示。
- 脚本是官方 `demo_find_face.py` 原样，未改动（纯 ASCII，串口上传无损）。

## 板子文件系统当前状态

```
/flash/main.py      # 人脸检测脚本
/flash/labels.txt   # 残留（1000 类遗留，无用了，可删）
/flash/freq.conf    # 固件生成
```

## 后续方向

- ✅ 人脸**识别**（注册 + 比对）已做成，见 [face-recognize.md](face-recognize.md)
- 20 类目标检测（需走 MaixHub 机器码流程，模型不在官方 dl.sipeed.com 站）
- 二维码识别（`demo_scan_qr_code.py`）
