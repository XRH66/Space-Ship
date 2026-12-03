# Blender API 实测条目

> 只收实测条目。每条格式：**结论 / 版本 / 测法 / 失效条件**。
> 基线版本：Blender 4.5.12 LTS（build 2026-07-21），Python 3.11.11，自带 numpy 1.26.4。
> 测法统一为：无头进程 + `--factory-startup` + 空场景，脚本只读或临时建对象，不保存项目文件。
> 版本一变，先重跑对应探针再引用；不要把这里的结论当跨版本事实。

## 1. 渲染设备与撤销

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 1 | 无头 Cycles 的 `compute_device_type` 默认 `NONE`；切到 Cycles 后 `scene.cycles.device` 默认 `CPU`；`get_devices()` 之前设备表为空 | 4.5.12 | 读偏好与场景属性；调 `get_devices()` 前后对比设备数（0 → 3） | 设备管理或首选项默认值变化 |
| 2 | `preferences.edit.use_global_undo` 默认 `True`，`undo_steps` 32，`undo_memory_limit` 0（不限） | 4.5.12 | 读默认值；写 `False` 再读回 | 偏好默认值变化 |
| 3 | `bpy.ops.ed.undo_push(message=...)` 存在并返回 `FINISHED`；无头进程里一次 `undo()` 会跨过刚推的边界（实测 5 个对象回到 3） | 4.5.12 / 无头 | 建对象 → push → 再建 → undo，比对对象数 | 撤销系统改版；GUI 下的粒度需另测 |
| 4 | 每次渲染显式开 GPU 的写法：设 `compute_device_type` → `get_devices()` → 逐设备 `use=(type=='OPTIX')` → `scene.cycles.device='GPU'` | 4.5.12 | 同上，确认设备表非空后再设 | 设备后端改名 |

## 2. 节点与着色

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 5 | 节点默认名随界面语言变（中文界面下原理化 BSDF 节点名变为本地化名）；此时 `nodes["Principled BSDF"]` 抛 `KeyError`，按 `node.type` 查正常 | 4.5.12 | 切 `preferences.view.language` 后新建材质，打印节点名并按两种方式查找 | 翻译表或节点默认命名变化 |
| 6 | `ShaderNodeTexCoord` 输出含 `Object` / `Normal`；`ShaderNodeNewGeometry` 输出含 `Position` / `Normal` / `Pointiness`，且 `Pointiness` 只在前者之外的那个节点上 | 4.5.12 | 打印两个节点的输出名 | 节点改版 |
| 7 | `CompositorNodeGlare`：`glare_type` 默认 `STREAKS`；旧属性 `threshold` / `mix` 写入被忽略（回读仍 0，端口不变）；`size` 仍生效并映射到端口 `2^(size-9)`；端口名随类型变，STREAKS 下 `Size` / `Diagonal` 不能按名取 | 4.5.12 | 逐条隔离写旧属性并回读端口；遍历各类型的可达端口名 | 合成器节点改版 |
| 8 | Glare 的正确写法：先设 `glare_type`，再写 `inputs["Threshold"]` / `inputs["Strength"]`（必要时按索引取），写完回读 | 4.5.12 | 写端口后回读值 | 同上 |

## 3. 灯光、可见性与环境

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 9 | Light Linking 的两个槽在 **Object** 上：`obj.light_linking.receiver_collection` / `blocker_collection`；`Collection` 自身没有 `light_linking`；「排除」由集合成员的 `CollectionObject.light_linking.link_state = "EXCLUDE"` 表达（默认 `INCLUDE`） | 4.5.12 | 建集合与成员，打印属性列表；设 `EXCLUDE` 回读 | 灯光链接改版 |
| 10 | `world.cycles_visibility.scatter` 存在且默认 `True`；`scene.cycles.volume_bounces` 默认 `0` | 4.5.12 | 读世界可见性属性与 Cycles 反弹值 | 世界 / 体积设置改版 |
| 11 | `View3DShading` 有 `use_scene_lights`、`use_scene_world`、`use_scene_lights_render`、`use_scene_world_render`，默认都是 `False`；新建聚光灯 `shadow_soft_size` 默认 `0.0` | 4.5.12 | 读场景显示设置与新建灯数据 | 视口着色改版 |

## 4. 相机与输出

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 12 | 新建相机 `clip_end = 1000 m`、`clip_start = 0.1`、`lens = 50`；启动场景自带相机 `clip_end = 100 m` | 4.5.12 | 读新建相机与场景相机 | 启动文件或相机默认值变化 |
| 13 | `render.pixel_aspect_x/y` 默认 `1.0`，可写成 3:2 且不会自动纠正 | 4.5.12 | 读写对照 | 输出设置改版 |
| 14 | 4.5.12 有 `render.use_compositing`（bool）；**没有** `render.use_compositor`；纹理限制是 `preferences.system.gl_texture_limit`（枚举 `CLAMP_2048` 等），`View3DShading` 没有 `texture_limit`；`cycles.preview_pixel_size` **不存在** | 4.5.12 | 逐个 getattr / 列属性名 | 渲染设置改版 |
| 15 | 视口降载可用项：`cycles.preview_samples`、`cycles.use_preview_denoising` / `preview_denoiser`、AO 节点 `samples`、`cycles.bounces` 系列、`render.use_compositing` | 4.5.12 | 读默认值并写回 | 同上 |

## 5. 图像与打包

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 16 | `bpy.data.images.remove(img)` 会把引用该图的节点 `image` 清空（变 `None`），必须 load + pack 后回绑 | 4.5.12 | 建图 → 挂到图像纹理节点 → remove → 读 `node.image` | 图像 API 改版 |
| 17 | 源文件不可读时 `image.reload()` 静默把图变成 0×0（`has_data=False`），不抛异常；`load(check_existing=False)` 对不存在的路径会抛 `RuntimeError`；源缺失时 `pack()` 也抛 `RuntimeError` | 4.5.12 | 删源文件后 reload；对缺失路径 load / pack | 图像 API 改版 |
| 18 | `bpy.ops.file.pack_all()` 可用；判据是 `source=="FILE"` 的图逐张 `packed_file` 非空且尺寸 > 0；**打包后 `filepath` 仍是绝对路径**（能打开，但不是零依赖） | 4.5.12 | 建图 → save → pack_all → 读 `packed_file` / `filepath` | 打包 API 改版 |
| 19 | 外部库可计数、可移除：链接后 `len(bpy.data.libraries)` 增加，逐条 remove 后归零，链接对象随之消失 | 4.5.12 | 写一个临时库文件并 link，再 remove | 库 API 改版 |
| 20 | `scene.view_settings.view_transform` 默认 `AgX`；`look` 可设到 `AgX - Very High Contrast`；`exposure` 可写 | 4.5.12 | 读写对照 | 色彩管理默认值变化 |

## 6. 数值与几何

| # | 结论 | 版本 | 测法 | 失效条件 |
|---|---|---|---|---|
| 21 | 自带 numpy 1.26.4；`errstate(over=...)` 只作用于浮点（float32 溢出在 raise 下抛 `FloatingPointError`）；整数溢出在 ignore / raise 下都静默回绕；`uint32` 标量 × Python int 会提升到 int64 | 4.5.12 | 逐类构造溢出并读 dtype / 结果 | numpy 版本变化 |
| 22 | 程序化哈希必须用 `uint32` **数组**运算（或把乘数也写成 `uint32`）；`errstate` 不解决问题 | 4.5.12 | 同上 | 同上 |
| 23 | 镜像后物体空间法线不随物体旋转改变，世界法线会改变（实测绕 Z 转 60° 后从 ±1 变为 ±0.5 / ∓0.866）；按「法线 X > 阈值」的遮罩会同时命中另一侧朝内的表面 | 4.5.12 | 镜像盒子逐面打印法线与中心；旋转后再算世界法线 | 修改器或法线计算改版 |
| 24 | 镜像侧外向遮罩的写法：`sign(镜像零点的物体坐标) × 物体空间法线`，并写明「只在部件不绕其它轴旋转时成立」；要区分左右单侧内容时再加位置条件 | 4.5.12 | 同上，配合遮罩阈值逐面判定 | 同上 |
| 25 | 给 `location` 赋值后，`matrix_world` 要到 `view_layer.update()` 之后才刷新；刷新前读到的是旧矩阵（新建对象就是单位矩阵）。「先读 `matrix_world` 再写回」的换父保世界写法，对刚建或刚移动的对象会把它挪回旧位置——先 update 再读 | 4.5.12 | 新建空物体，设 `location=(0,0,1.8)`，update 前后各读一次 `matrix_world.translation`：前 (0,0,0)，后 (0,0,1.8) | 依赖图刷新机制改版 |
| 26 | `matrix_world` 是 float32：赋 1.8 读回 1.7999999523；位置比较的容差不要小于约 1e-6（大坐标按相对量放宽） | 4.5.12 | 同上，读回值与 1.8 做 `==` 比较为 False | 矩阵存储精度改版 |
| 27 | `bpy.ops.wm.save_as_mainfile = None` 不报错也不生效（赋值后读回仍是算子对象），拿它当防存盘护栏等于没装；要用代理对象包住 `bpy.ops.wm`，或在调用层拦截 | 4.5.12 | 赋 `None` 后读回类型：`_BPyOpsSubModOp` | `bpy.ops` 模块实现改版 |
| 28 | `Noise Texture`（3D / fBM / Roughness 0.5 / Distortion 0）的 Fac 沿物体空间一条直线做自相关，第一次降到 1/e 的滞后距离 = **常数 / Scale**：一般位置 `Detail` 0 为 **0.53**，`Detail` 2（默认）为 **0.45** | 4.5.12 | 无头空场景：正交相机把长条平面 1:1 映到 4096 点 × 64 条逐行错开的直线，Emission 把 Fac 渲进 32 位线性 EXR 再读像素；先用线性斜坡标定「像素 ↔ 物体空间」。采样位置三种都测：一般位置（每行 y、z 非整数错开，3 组合成种子）、格面 z=0、半格 z=0.5/Scale。另经第二条独立通路复测：几何节点把 Fac 写进顶点 Z 直接读求值顶点（不经渲染），一般位置 0.54 / 0.47，与上值差约 3%，在位置离散之内 | Scale 语义或噪声基改版。**位置相关**：在整数坐标平面上偏低 15%–20%，在半格上偏高约 10%；需要精确值时，在自己的采样位置上测 |
| 29 | 无头里 `--python` 脚本抛异常时，**进程退出码默认仍是 0**；`--python-exit-code N` 能让它以 N 退出，但**这个参数必须写在 `--python` 之前**，写在后面不生效（仍退 0） | 4.5.12 | 同一个 `raise RuntimeError` 的脚本跑五种：无参数 → 0（有 Traceback）；`--python-exit-code 1` 在前 → 1；`--python-exit-code 7` 在前 → 7；同一参数放在 `--python` 之后 → 0；干净脚本 + 该参数 → 0（不误报） | Blender 改参数解析顺序时重测。主控复测补充（同版本）：`--python-expr` 同样受这个开关管（开关在前、表达式抛异常 → 1）；脚本自己 `sys.exit(N)` 时不加开关也以 N 退出；写在 `--` 之后的 `--python-exit-code` 只是传给脚本的参数，不生效；开关在前时对其后多个 `--python` 都有效。经插件在 GUI 会话里执行的代码不走进程退出码，看插件回执 |
| 30 | Blender 自带 Python **默认不读系统环境变量**：`PYTHONDONTWRITEBYTECODE=1 blender -b …` 不生效，脚本 import 的兄弟模块照样在其目录下写 `__pycache__` | 4.5.12 | 同一个会 import 兄弟模块的 bpy 自检（`build_bpy.py -- --selftest`）跑三种：只设环境变量 → 写出 3 个 `.pyc`；环境变量加 `--python-use-system-env` → 0 个；不设环境变量、在 `--python` 前加 `--python-expr "import sys; sys.dont_write_bytecode=True"` → 0 个，自检照常 16/16 | Blender 改 Python 初始化方式时重测。`--python-use-system-env` 会把 `PYTHONPATH` 等系统变量一起带进来，可能混进用户 site-packages；只想不写缓存时优先用 `--python-expr` 那种 |

## 7. 不收录（需要活 GUI / 真实桌面 / 第三方插件）

以下只作为运维规则写在 `toolchain.md`，不作为 API 事实：桥接注入后的 Ctrl+Z 粒度、端口监听但主线程假活、后台终端拉起的窗口可见性、第三方插件自带自动保存。

## 8. 版本取舍

不要用版本号推断能力。同一大版本的不同安装包里，目标架构的 kernel 可能已经存在；判断办法是列安装包内的 kernel 文件，或直接跑一次 GPU 渲染看设备与耗时。选哪个版本要写实测理由，不写「某版本不支持」。
