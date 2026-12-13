# 人脸识别（注册 + 认人，KPU 三模型方案）

日期：2026-12-13

在「人脸检测」基础上，升级到「人脸识别」：不仅能框出人脸，还能**提取人脸特征、
和已注册的人脸比对、认出是谁**。是 K210 上最经典的 KPU 演示，但也是踩坑最多的一条路。

> 前置：需先跑通 [find-face.md](find-face.md) 的人脸检测。

## 结论先行

| 项目 | 事实 |
|------|------|
| 模型 | 3 个加密 `.smodel`（绑定机器码，从 MaixHub 下载） |
| 模型地址 | 检测 `0x300000` / 关键点 `0x400000` / 特征提取 `0x500000` |
| 固件要求 | **必须换 kmodel v4 支持固件**（`.smodel` 是加密 kmodel v4） |
| 固件文件 | `maixpy_v0.6.2_32_gf1cc361a5_minimum_with_kmodel_v4_support.bin`（1,071,232 字节） |
| GC 堆 | **必须调大到 1MB**（默认 512KB 不够，见坑 3） |
| 核心 API | `kpu.face_encode` / `kpu.face_compare`（比对用） |
| 帧率 | ~39 fps（比人脸检测更快，v4 固件优化） |

## 完整流程（分 4 步）

### 第 1 步：获取机器码（一次性，不可逆）

`.smodel` 是加密模型，**必须绑定自己板子的机器码**才能解密运行。

1. 烧 `key_gen_v1.2.bin`（`dl.sipeed.com/MAIX/MaixHub_Tools/key_gen_v1.2.bin`，69,824 字节）
2. 复位，串口打印 32 字节机器码（本板：`4f38c42c11d5f45f4d2bffbc822b3ba0`）
3. **⚠️ 此操作永久关闭 JTAG 调试口 + 写入一次性 AES KEY，不可逆**（纯 MaixPy 开发无影响）

### 第 2 步：MaixHub 下载模型（需本人操作）

1. 注册 https://maixhub.com
2. 人脸识别模型 `model/zoo/60`
3. 下载时填入机器码，得到 `FaceRecognization.zip`
4. 解压得 3 个 `.smodel` + 1 个 `main.py`：
   - `FaceDetection.smodel`（388,792 字节，检测）
   - `FaceLandmarkDetection.smodel`（250,584 字节，关键点）
   - `FeatureExtraction.smodel`（364,744 字节，特征提取）

### 第 3 步：换固件 + 烧模型

**换 kmodel v4 固件**（`.smodel` 是加密 kmodel v4，普通 minimum 固件只支持 v3）：

```bash
# 固件已存 firmware/maixpy_minimum_kmodel_v4.bin
.venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio \
  firmware/maixpy_minimum_kmodel_v4.bin
```

**烧 3 个模型**（命令行 kflash 旧版不支持烧到指定偏移，需自己打包 kfpkg）：

```bash
# 已打包成 firmware/face_recognition.kfpkg（flash-list.json 指定 3 个地址）
.venv-k210/bin/kflash -p /dev/cu.usbserial-00320000000 -b 115200 -f 1 -i qio \
  firmware/face_recognition.kfpkg
```

kfpkg 的 `flash-list.json` 内容（关键：`address` 用十进制）：

```json
{
  "version": "0.1.0",
  "files": [
    {"address": 3145728, "bin": "FaceDetection.smodel", "sha256Prefix": false},
    {"address": 4194304, "bin": "FaceLandmarkDetection.smodel", "sha256Prefix": false},
    {"address": 5242880, "bin": "FeatureExtraction.smodel", "sha256Prefix": false}
  ]
}
```

> 3145728 = 0x300000，4194304 = 0x400000，5242880 = 0x500000。

### 第 4 步：改脚本 + 调 GC 堆 + 上传

1. **改脚本**：把官方 `main.py` 里的 `/sd/xxx.smodel` 改成 Flash 地址加载：
   ```python
   task_fd = kpu.load(0x300000)  # 检测
   task_ld = kpu.load(0x400000)  # 关键点
   task_fe = kpu.load(0x500000)  # 特征提取
   ```
2. **调 GC 堆到 1MB**（见坑 3）：
   ```python
   from Maix import utils
   import machine
   utils.gc_heap_size(1024*1024)  # 1MB
   machine.reset()
   ```
3. 上传脚本存成 `/flash/main.py`（已存 `scripts/face_recognize.py`）

## 使用（注册 + 识别）

- **注册**：人脸正对摄像头，出现框 + 5 个圆点后，**按 BOOT 键**录入
- 名字写死 `Mr.1` ~ `Mr.10`（最多 10 人），按 BOOT 一次注册一个，顺序对应
- **识别**：注册过的人脸 → 绿色 `Mr.N :xx.x`；未注册 → 红色 `X :xx.x`（分数 > 85 判同人）
- **⚠️ 注册信息存在内存，断电丢失**（脚本没写 Flash/SD 卡）

## 坑（本次踩的，务必记住）

### 坑 1：必须换 kmodel v4 固件，否则 `.smodel` 加载报版本错

`.smodel` 是加密 kmodel v4。普通 `maixpy_minimum.bin`（v0.6.2-89）只支持 kmodel v3，
直接 `kpu.load` 会报 `ERR_KMODEL_VERSION: only support kmodel V3/V4`。

**解法**：换 `maixpy_v0.6.2_32_gf1cc361a5_minimum_with_kmodel_v4_support.bin`。
这是 minimum 版 + kmodel v4 支持，API 精简、内存占用小，是最适配的固件。

### 坑 2：`kpu.deinit()` 在 v0.6.2 不存在，模型槽位靠 gc 回收

官方脚本末尾注释掉的 `kpu.deinit(task_fd)` 是**错误的 API 名**。实测：

```
AttributeError: 'kpu_net' object has no attribute 'deinit'
```

v0.6.2 的 `kpu_net` 对象没有 `deinit()` 方法，模型槽位的释放靠 `gc.collect()` 触发
`kpu_net __del__`。所以脚本里不要试图调 deinit，让 GC 自动处理。

### 坑 3：三个模型同时加载会 OOM，GC 堆必须调到 1MB

三个模型加载后，普通 GC 堆被压到只剩 ~60KB，`image.Image(size=(128,128))` 分配失败：

```
MemoryError: Out of normal MicroPython Heap Memory!
```

**注意方向和 1000 类模型相反**：1000 类是「模型太大要缩 GC 堆」；人脸识别三模型用的是
KPU 专用内存（2MB，够用），但**图像处理缓冲区吃普通堆**，所以要**把 GC 堆调大**到 1MB。

系统堆有 2.7MB 富余，分 1MB 给 GC 堆完全没问题。

### 坑 4：KPU 最多同时加载 5 个模型，反复测试会 ERR_MODELS_FULL

KPU 硬限制：**同时最多 5 个模型**。反复手动测试（exec / 逐步执行）会累积模型槽位，
因为 v0.6.2 没有 deinit（见坑 2），槽位不随中断释放。

```
ValueError: [MAIXPY]kpu: load error:2009, ERR_MODELS_FULL: we only support load 5 models in the same time
```

**这是官方已知 bug**（GitHub issue #477）：每次复位自动跑 main.py 都会重新 load 3 个模型，
槽位越积越多，超过 5 个就报错、脚本静默退出（画面静止 + 无输出）。

**解法**：
- 冷启动（彻底断电重插 USB）会清空槽位，上电自动运行正常
- 反复测试后报 FULL 时，手动 `gc.collect()` 或置 `task_* = None` 再 gc，清空槽位
- 日常使用「插电 → 自动跑」不会触发（冷启动槽位是干净的）

### 坑 5：DTR/RTS 软复位不可靠，读不到输出用物理 RST

排查「上电画面静止、串口无输出」时，DTR/RTS 软复位经常读到 0 字节（连 boot banner 都没有）。
**物理按键 RST 才是可靠触发**。开 miniterm 监听 + 按 RST 键，能稳定抓到完整输出。

### 坑 6：屏幕方向（摄像头装法导致画面颠倒）

官方脚本默认 `set_hmirror(1)` + `set_vflip(1)`（为倒装摄像头的板子准备）。本板摄像头正装，
两参数都要改成 0：

```python
sensor.set_hmirror(0)
sensor.set_vflip(0)
```

## 板子文件系统当前状态

```
/flash/main.py      # 人脸识别脚本（face_recognize.py）
/flash/freq.conf    # 固件生成
```

## 后续方向

- **断电存储**：把注册特征写 Flash/SD 卡，断电不丢（需额外改脚本）
- **改名字**：`names` 列表改成真名（中文名需特殊处理编码）
- 20 类目标检测、二维码识别等（见 find-face.md 后续方向）
