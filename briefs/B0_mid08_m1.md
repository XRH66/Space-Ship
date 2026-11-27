# B0 · 08 模块材质首轮（mid08_m1）：成因分层写实材质

老大口径：
1. **旧化程度**：轻-中度工业服役感（有逐板色差、缝脏、克制棱损，不脏不破）。
2. **橙色倾向**：比 v13f 现有 `(0.4793, 0.1170, 0.0360)` 再略微偏深沉一些。
3. **副本作业**：严格在现有白模封版快照 `build/epochs/mid08_epoch1_clay_done.blend` 的**副本**上做，绝不修改原快照、绝不改动任何几何、绝不改 `spec.py` 或 `modules/mod_B0_mid08.py`。

---

## 0. 现状与约束（主控无头探针实测于 `mid08_epoch1_clay_done.blend`）

- 源快照：`build/epochs/mid08_epoch1_clay_done.blend`（**只读**）
- 实测几何基线：`objects = 51`（49 MESH + `CAM` + `SUN`），`tris = 13398`，`nonmanifold = 0`，`degenerate = 0`，`non_unit_scale = []`（全部网格 `scale = (1,1,1)`，Object 坐标直接是世界米制）。
- 现有 6 个材质 ID（保留不动，见 D028）：`M_Orange`、`M_Gunmetal`、`M_Black`、`M_White`、`M_LabelGrey`、`M_RedLamp`。
- **绝对禁止**：修改任何网格顶点/面/修改器/变换/材质槽分配；使用任何第三方噪波插件节点（只用 Blender 4.5.12 原生 ShaderNode）。

---

## 1. 需新建的两个文件

### 1.1 `modules/mat_B0_mid08.py`
纯 bpy 原生着色节点构建器，参考 `C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts\layered_material.py` 的 `SB` 模式（自包含实现即可，不强依赖外部脚本路径）。
- 顶部集中定义 `MAT_SPEC` 参数字典（所有颜色为线性 RGB，尺度单位 `1/m`，基于 Object 空间坐标 + `Object Info -> Random` 逐件偏移）。
- 暴露入口 `apply_materials()`：遍历 6 个既有材质，清空并重建各自节点树，同步更新 `m.diffuse_color` 预览色；返回各材质节点数与链接数字典。
- **Blender 4.5.12 节点接口注意**：
  - `ShaderNodeMix` 用 `data_type='RGBA'`，输入索引 `0=Factor, 6=A, 7=B`，输出索引 `2=Result`。
  - `Principled BSDF` 接口名用 `"Specular IOR Level"`、`"Coat Weight"`、`"Coat Roughness"`、`"Emission Color"`、`"Emission Strength"`。
  - `ShaderNodeAmbientOcclusion(samples=8, inside=True)` 取凸棱度时**必须反映射**（平面≈1，凸棱=低值 → `MapRange(From Min=0.96, From Max=0.58, To Min=0.0, To Max=1.0, clamp=True, SMOOTHSTEP)`）。

#### 6 个材质的精确配方（按成因分层）

1. **`M_Orange`（深沉工业暖橙烤漆装甲）**
   - **底色 + 逐板色差**：主色 `col = (0.385, 0.088, 0.025)`，暖偏 `warm = (0.430, 0.105, 0.030)`（`Object Info -> Random` 混入 `0..0.35`），再用 `fract(Random * 7.13)` 做 `±6%` 明度差（`0.94..1.06`）。
   - **大尺度斑驳**：`Noise(scale=0.55, detail=5.0, roughness=0.60)` → 明度 `0.89..1.08`（轻度褪色与漆面不均）。
   - **中尺度斑驳**：`Noise(scale=3.2, detail=6.0, roughness=0.62)` → 明度 `0.92..1.06`。
   - **立面轻流痕**：坐标乘 `(4.5, 4.5, 0.35)` 的 `Noise(scale=1.0, detail=4.0, roughness=0.55)`，MapRange `0.52..0.76 -> 0..1`，乘 `(1 - |Normal.z|)` 限竖直面，以系数 `0.18` 压暗到 `0.55 * c`。
   - **缝脏（AO 外向）**：`AO(dist=0.22, inside=False)`，`g = clamp((1 - AO) * 0.55)`，混向 `0.38 * c`。
   - **克制棱损（露底金属）**：`edge = AO(dist=0.035, inside=True)` 反映射 `0.96..0.58 -> 0..1`（SMOOTHSTEP），乘以打碎噪波 `Noise(scale=6.5, detail=8.0, roughness=0.68)` MapRange `0.46..0.68 -> 0..1`，再乘上限 `0.45` 得 `chip`；`chip` 处颜色混向底金属 `(0.22, 0.23, 0.25)`。
   - **金属度 / 粗糙度 / 清漆**：
     - `Metallic`：`0.08` 按 `chip` 混向 `0.85`。
     - `Roughness`：由大+中尺度同源噪波映射到 `0.38..0.56`，缝脏 `g` 处略加粗糙 `+0.10`（clamp），棱损 `chip` 处混向 `0.28`。
     - `Coat Weight`：`0.12 * (1 - chip)`，`Coat Roughness = 0.25`。
   - **两级串联 Bump**：
     - 宏观板面微起伏：`Noise(scale=1.8, detail=3.0)` → `Bump(strength=0.08, distance=0.002)`
     - 细烤漆橘皮颗粒：`Noise(scale=65.0, detail=5.0)` → `Bump(strength=0.14, distance=0.0005)`（接在宏观 Bump Normal 后）。

2. **`M_Gunmetal`（深炭金属骨架 / 百叶 / 颈横块 / 机械细节）**
   - **底色 + 逐件色差**：`col = (0.052, 0.054, 0.062)`，冷暖偏 `(0.068, 0.066, 0.064)` 混 `0..0.3`，逐件明度 `±8%`。
   - **沿 Y 轧制拉丝**：坐标乘 `(6.0, 0.6, 6.0)` 的 `Noise(scale=4.0, detail=6.0, roughness=0.6)`，轻微调明度 `0.90..1.10`。
   - **中尺度油污斑**：`Noise(scale=2.8, detail=5.0)`，主要驱动粗糙度变化，颜色仅压暗 `0.15`。
   - **缝脏**：`AO(dist=0.15, inside=False)`，`ao_k = 0.65`，压暗到 `0.32 * c`。
   - **棱边磨亮**：`AO(dist=0.020, inside=True)` 反映射 `0.96..0.60 -> 0..1`，乘 `0.45`，提亮至 `1.75 * c`。
   - **金属 / 粗糙 / Bump**：`Metallic = 0.85`；`Roughness` 映射 `0.32..0.56`，棱边减 `0.12`（clamp 最低 `0.22`）；拉丝+细粒 `Bump(strength=0.12, distance=0.0008)`。

3. **`M_LabelGrey`（外露机加工钢 / 172 颗螺栓 / N2·N7 亮横梁 / 铭牌）**
   - **底色 + 逐件微差**：`col = (0.38, 0.39, 0.42)`，逐件明度 `±6%`。
   - **细拉丝 + 轻氧化**：`Noise(scale=12.0, detail=5.0)` 调明度 `0.90..1.08`；`AO(dist=0.10)` `ao_k=0.45` 轻微缝脏；`edge(dist=0.015)` 乘 `0.30` 提亮至 `1.35 * c`。
   - **金属 / 粗糙 / Bump**：`Metallic = 0.92`；`Roughness` `0.22..0.40`（同源噪波，棱边减 `0.06`）；`Bump(strength=0.08, distance=0.0005)`。

4. **`M_White`（工业喷涂白标识：`08` / 警示纹 / 白环 / 框铭牌白框）**
   - **底色 + 泛旧**：偏暖工业白 `col = (0.70, 0.68, 0.64)`，大/中尺度斑驳（`scale=1.5` 与 `6.0`）明度 `0.90..1.04`。
   - **缝脏 + 边缘微磨**：`AO(dist=0.15)` `ao_k=0.45`；`edge(dist=0.020)` 反映射 × `Noise(scale=10.0)` 乘 `0.30` 混向浅暖灰 `(0.36, 0.24, 0.18)`，让标识边缘与橙甲融合不飘。
   - **金属 / 粗糙 / Bump**：`Metallic = 0.0`；`Roughness = 0.46..0.66`；细喷漆颗粒 `Noise(scale=70.0)` `Bump(strength=0.10, distance=0.0004)`。

5. **`M_Black`（深腔吸光黑：背板 / 颈芯墙 / 深槽 / 窗）**
   - **底色**：深炭黑 `(0.008, 0.008, 0.010)`（非纯 0），中尺度噪波（`scale=5.0`）微调 `0.85..1.15`。
   - **金属 / 粗糙 / 镜面 / Bump**：`Metallic = 0.0`，`Roughness = 0.82..0.94`，`Specular IOR Level = 0.08`，细粒 `Bump(strength=0.06, distance=0.0003)`。

6. **`M_RedLamp`（航行红灯）**
   - `Base Color = (0.55, 0.02, 0.012)`，`Metallic = 0.0`，`Roughness = 0.20`，`Coat Weight = 0.50`，`Emission Color = (1.0, 0.05, 0.02)`，`Emission Strength = 4.0`。

---

### 1.2 `tools/run_mat_mid08.py`
无头运行与验收脚本：
```
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_mat_mid08.py -- mid08_m1
```
执行步骤：
1. 计算源快照 `build/epochs/mid08_epoch1_clay_done.blend` 的 `sha256_before`。
2. 用 `shutil.copy2` 复制到 `build/samples/<out_name>.blend`（默认 `mid08_m1.blend`）。
3. `bpy.ops.wm.open_mainfile(filepath=out_blend)` 打开副本；执行前设 `bpy.context.preferences.edit.use_global_undo = False`（结束后恢复 `True`）。
4. 调用 `mat_B0_mid08.apply_materials()`。
5. **几何冻结断言**（全部写入 `DSH_RESULT`，任一不符则 `ok=False` 并报错退出）：
   - `objects == 51`、`meshes == 49`、`tris == 13398`、`nonmanifold == 0`、`degenerate == 0`
   - 6 个材质名齐备且每个材质 `use_nodes == True`、节点数 > 3（`M_RedLamp` ≥ 2）、Principled BSDF 连接到 Material Output
   - 49 个网格均无空材质槽
6. `bpy.ops.wm.save_as_mainfile(filepath=out_blend)` 保存副本（保留原 `CAM` / `SUN` / `W_RIG`，不把临时侧光写进 `.blend`）。
7. 获取 `build/render.lock` 文件互斥锁（**Windows 环境禁止用 `fcntl`**；请用 `os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)` 轮询获取，`try/finally` 中 `os.remove` 释放），显式开启 **Cycles OPTIX GPU**：
   ```python
   p = bpy.context.preferences.addons['cycles'].preferences
   p.compute_device_type = 'OPTIX'
   p.get_devices()
   for d in p.devices: d.use = (d.type == 'OPTIX')
   scene.cycles.device = 'GPU'
   ```
   参数：`samples = 128`，`use_denoising = True`，`denoiser = 'OPENIMAGEDENOISE'`，`denoising_use_gpu = True`，`res = 1920x1080`，`view_transform = 'Standard'`，`look = 'None'`。
8. **出图**（全部输出到 `renders/sample/`；整体包围盒 `bb` 按 49 个 MESH 求值后的世界顶点计算）：
   - **主视图**（使用文件内既有 `SUN` 与 `scene.world`，与 v13f 同光照口径便于对比）：
     - `mid08_m1_side.png` + `mid08_m1_compare.png`（`side` 相机 `ORTHO`、`sensor_fit='HORIZONTAL'`、`ortho_scale = (hi_y - lo_y) + 1.6`，位置 `(hi_x + 30.0, cy, cz)` 看向 `(hi_x, cy, cz)`；复用 `tools/run_module.py` 的 `compare_image` 逻辑，与 `spaceship_3view.jpg` 窗口 `(398, 672, 480, 660)` 并排）
     - `mid08_m1_oblique.png`（与 `run_module.py` 同机位：`PERSP 40mm`，沿 `(0.62, -0.62, 0.46)` 距包围盒中心 `26.0 m`）
   - **4 张侧光近景特写**（临时调 `SUN` 方向为侧向硬光 `d = Vector((0.35, -0.78, 0.52)).normalized()`、`energy = 3.5`、`angle = radians(1.5)`，`scene.world` Background Strength 临时调 `0.45`，分辨率 `1280x720`，`samples = 128`；不存盘）：
     1. `mid08_m1_close_raise.png`：`PERSP 45mm`，cam `(11.8, -2.5, 4.4)` → target `(8.4, -0.8, 3.2)`（叠板切角 + 螺栓 + 白环 + 上肩斜面）
     2. `mid08_m1_close_08.png`：`PERSP 45mm`，cam `(11.9, 3.3, -0.2)` → target `(8.8, 4.4, -0.6)`（`08` 编号 + 警示纹 + 主缝）
     3. `mid08_m1_close_hatch.png`：`PERSP 45mm`，cam `(11.6, 4.1, 2.9)` → target `(8.5, 5.4, 2.2)`（检修门 + 窗百叶 + D3 百叶）
     4. `mid08_m1_close_neck.png`：`PERSP 42mm`，cam `(12.2, 6.8, 2.6)` → target `(8.4, 8.3, 1.3)`（颈部横块 N1–N8 + 端盖竖警示纹）
9. 复算源快照 `sha256_after`，断言 `sha256_before == sha256_after`。
10. 打印单行 `DSH_RESULT {...}`（含几何冻结数字、源快照 sha256 一致性、6 材质节点统计、主色/侧视三段亮度 `bands_measure`、全部图路径与渲染耗时）。

---

## 2. 冻结清单
- `build/epochs/mid08_epoch1_clay_done.blend`（只读，sha256 不可变）
- `build/samples/mid08_v13f.blend`、`modules/mod_B0_mid08.py`、`spec.py`
- 08 模块全部 49 个网格的顶点、面、倒角、材质槽归属

---

## 3. 验收与汇报
- 全部校验项必须通过，任一不过不许交。
- 不要碰 GUI Blender（送显由主控验收后执行）。
- 汇报 ≤ 12 行：创建了什么文件、几何冻结与 sha256 校验数字、6 材质节点数、渲染耗时、6 张出图路径、若有未达标项说明原因。
