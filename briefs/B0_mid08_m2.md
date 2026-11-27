# B0 · 08 模块材质第二轮（mid08_m2）：强化三尺度噪波对比 + 科幻重工装甲纹路

> 本会话为**全新材质专用会话**（与几何建模会话隔离）。本单严格只改 `modules/mat_B0_mid08.py`（先存快照 `modules/versions/mat_mid08_m1.py`），通过 `tools/run_mat_mid08.py -- mid08_m2` 在 `build/epochs/mid08_epoch1_clay_done.blend` 的**副本**上运行并出图。**严禁修改任何几何、`spec.py`、`modules/mod_B0_mid08.py` 或源快照。**

老大看 `mid08_m1` 后指出：
1. **效果不够强烈，噪波感觉没有利用上**；
2. **不只是做材料本身物理属性，还要把科幻风格的工业装甲纹路做上去**；
3. 维持整体口径：**轻-中度工业服役感（不脏不破）+ 深沉重工暖橙**。

---

## 0. 根因（主控实查 `modules/mat_B0_mid08.py`）

1. **噪波动态范围被严重压缩**：`m1` 中多处把 `ShaderNodeTexNoise.Fac` 用 `MapRange(From Min=0.0, From Max=1.0)` 映射到窄区间（如 `0.89..1.08`、`0.38..0.56`）。Blender 原生 Noise 的 `Fac` 实际集中在 `0.32..0.68`，导致颜色变化只剩 ±2–3%、粗糙度几乎成常数、Bump（`dist=0.0005`）被 OIDN 去噪抹平。
2. **立面竖向流痕像木纹**：`flow` 铺满整面立面无遮罩，远看呈均匀竖条。
3. **缺少程序化科幻装甲纹路**：仅有纯材料噪波，缺少重工星舰的次级模块化分块色差、局部细工艺刻缝、重涂暗块与沿航向（Y 轴）微划痕。

---

## 1. 修改（改 `modules/mat_B0_mid08.py`，不改几何与槽名）

先复制现版 `modules/mat_B0_mid08.py` → `modules/versions/mat_mid08_m1.py`。

### 1.0 通用硬规则
- **所有 `Noise.Fac` 映射必须先拉伸有效区间**：一律用 `MapRange(From Min=0.32, From Max=0.68, interp='SMOOTHSTEP', clamp=True)`（或更窄阈值），严禁再写 `From Min=0.0, From Max=1.0`。
- **所有 `ShaderNodeTexBrick` 投射平面**：从 `Object` 坐标分离出 `(Y, Z, 0.0)` 组合为 2D 向量接入 `Brick.Vector`（沿侧视 Y-Z 正交直刀，符合 D008，不出现斜砖纹）；将 `Color1=(0,0,0,1)`、`Color2=(1,1,1,1)`、`Mortar=(0.5,0.5,0.5,1)`，用 `SeparateColor` 取 R 通道作为每块 `0..1` 随机数 `cell_rnd`，用 `Fac` 作为缝掩膜（缝=1，块面=0）。
- 仅使用 Blender 4.5.12 原生 ShaderNode。

### 1.1 `M_Orange`（深沉暖橙 + 科幻次级装甲纹路 + 强三尺度层次）
1. **底色 + 逐板色差**：
   - `col = (0.375, 0.084, 0.023)`，`warm = (0.435, 0.108, 0.032)`，`warm_mix = 0.40`；逐对象 `Object Info -> Random` 明度差 `±8%`（`0.92..1.08`）。
2. **科幻次级装甲纹路（Y-Z 正交 `ShaderNodeTexBrick`，局部留白不铺满）**：
   - **大块次级分块**：`Scale=1.0, Brick Width=1.85, Row Height=0.92, Offset=0.38, Offset Frequency=2, Mortar Size=0.011, Mortar Smooth=0.08`。
   - **子板明度/色差**：用 `cell_rnd` 映射 `0.88..1.10` 乘入底色（让大块装甲呈现模块化拼装的微妙深浅分块）。
   - **局部检修重涂暗块（~12% 区块）**：`patch = MapRange(cell_rnd, 0.86, 0.90, 0.0, 1.0, SMOOTHSTEP)`，在 `patch` 处颜色压暗到 `0.72 * col` 且略去饱和（混 `0.25` 向暗棕灰 `(0.14, 0.09, 0.07)`），粗糙度 `+0.14`。
   - **局部次级微刻缝（70/20/10 留白）**：大尺度区域遮罩 `seam_zone = MapRange(Noise(co, scale=0.38, detail=3.0), 0.46, 0.56, 0.0, 1.0, SMOOTHSTEP)`，令 `tech_seam = brick_fac * seam_zone`（只出现在约 45% 区域，不变成满墙砖墙）；缝处颜色压暗至 `0.38 * col`，并输出凹槽高度（用于 Bump 下凹）。
3. **三尺度漆面噪波（强对比、真实可读）**：
   - **大尺度斑驳**：`nL = MapRange(Noise(co, scale=0.45, detail=5.0, rough=0.60), 0.32, 0.68, 0.0, 1.0, SMOOTHSTEP)` → 明度 `0.80..1.14`。
   - **中尺度漆面磨损**：`nM = MapRange(Noise(co, scale=2.6, detail=7.0, rough=0.65), 0.32, 0.68, 0.0, 1.0, SMOOTHSTEP)` → 明度 `0.84..1.12`。
   - **沿航向（Y 轴）气动微划痕/冲刷**（替代原木纹 Z 流痕！）：坐标乘 `(12.0, 0.55, 12.0)` 做 `Noise(scale=1.0, detail=6.0, rough=0.65)`，窄阈值 `streak = MapRange(..., 0.58, 0.72, 0.0, 1.0, SMOOTHSTEP)` 乘以中尺度遮罩 `0.6` → 轻微提亮 `1.12` 并降低粗糙度 `-0.14`（呈现高速航行沿船身方向的细长微刮擦感）。
4. **缝脏（AO 外向 + 局部缝下污渍）**：
   - `AO(dist=0.30, inside=False)`，`g = clamp((1 - AO) * 0.78)`，并叠加局部斑驳打碎（`g * MapRange(nM, 0, 1, 0.65, 1.25)`），凹处压暗到 `0.24 * col`。
5. **清晰克制的棱损露底金属**：
   - `edge = MapRange(AO(dist=0.045, inside=True), 0.97, 0.55, 0.0, 1.0, SMOOTHSTEP)`；
   - 打碎噪波 `chip_n = MapRange(Noise(co, scale=5.5, detail=8.0, rough=0.70), 0.42, 0.64, 0.0, 1.0, SMOOTHSTEP)`；
   - `chip = clamp(edge * chip_n * 0.78)`（只集中于折线、切角、面板凸棱，不侵占大面）；
   - `chip` 处颜色混向冷钢底材 `(0.34, 0.36, 0.40)`。
6. **金属度 / 宽跨度粗糙度 / 清漆**：
   - `Metallic`：`0.10` 按 `chip` 混向 `0.92`。
   - `Roughness`：由 `0.5 * nL + 0.5 * nM` 映射到 **`0.26..0.66`**，加 `patch * 0.14` + `g * 0.18` - `streak * 0.14`，再按 `chip` 混向 `0.22`（clamp `0.18..0.85`）。
   - `Coat Weight`：`0.18 * (1 - chip) * (1 - g * 0.7)`，`Coat Roughness = 0.22`。
7. **三级物理 Bump 串联（确保近景与斜视清晰可读、不被 OIDN 抹平）**：
   - ① 宏观板面微起伏：`Noise(co, scale=1.6, detail=3.0)` → `Bump(strength=0.22, dist=0.0025)`
   - ② 次级科幻微刻缝凹陷：`1.0 - tech_seam` → `Bump(strength=0.45, dist=0.006)`
   - ③ 烤漆颗粒 + 航向细划痕：`Noise(co, scale=28.0, detail=6.0) - streak * 0.45` → `Bump(strength=0.26, dist=0.0012)`

### 1.2 `M_Gunmetal`（深炭冷金属 + 科幻机加工网格暗纹）
- **底色提亮增强金属感**：`col = (0.078, 0.082, 0.092)`，暖冷偏 `(0.105, 0.102, 0.098)` 混 `0..0.35`，逐件 `±10%`。
- **科幻机加工暗纹**：Y-Z 平面 `Brick(Scale=1.0, Brick Width=0.52, Row Height=0.26, Offset=0.5, Mortar Size=0.006, Mortar Smooth=0.05)` 乘大尺度遮罩（约 50% 区域出现）→ 细机械接缝压暗 `0.45` + 凹槽 Bump（`strength=0.35, dist=0.003`）；`cell_rnd` 驱动微弱子块色差 `0.90..1.10`。
- **沿 Y 拉丝 + 宽粗糙度油斑**：拉丝噪波 `From 0.32..0.68`，中尺度油斑 `From 0.32..0.68` 驱动粗糙度 **`0.22..0.58`**。
- **缝脏与锐利棱边高光**：`AO(dist=0.18, inside=False)` `ao_k=0.75`；`edge(dist=0.025, inside=True)` `0.97..0.56 -> 0..1` 乘 `0.65` 提亮至 `2.1 * c` 并压低粗糙度至 `0.18`。
- `Metallic = 0.88`，串联机加工缝 Bump + 拉丝细纹 `Bump(strength=0.24, dist=0.0012)`。

### 1.3 `M_LabelGrey`（机加工裸钢 / 172 颗螺栓 / N2·N7 亮横梁）
- 底色 `(0.40, 0.42, 0.46)`，拉丝与氧化噪波用 `From 0.32..0.68` 驱动明度 `0.82..1.12` 与粗糙度 **`0.16..0.44`**；缝脏 `ao_k=0.60`；棱边高光 `gain=1.45`；`Metallic = 0.94`；`Bump(strength=0.18, dist=0.0008)`。

### 1.4 `M_White`（工业喷涂白标识：`08` / 警示纹 / 白环）
- 底色 `(0.72, 0.70, 0.65)`，噪波 `From 0.32..0.68` 驱动泛旧斑驳 `0.84..1.06` 与粗糙度 `0.38..0.68`。
- **边缘与局部掉漆感**（保留主体清晰可读）：`edge(dist=0.025)` × `Noise(scale=12.0, From 0.44..0.66)` 乘 `0.55` + 极少量面内细划痕（`streak` 乘 `0.25`），混向深暗底漆 `(0.26, 0.14, 0.10)`，同时在掉漆处叠加微弱下凹 Bump。
- 细喷漆颗粒 `Noise(scale=35.0)` `Bump(strength=0.20, dist=0.0008)`。

### 1.5 `M_Black` & `M_RedLamp`
- `M_Black`：深炭黑 `(0.010, 0.010, 0.012)`，噪波 `From 0.32..0.68` 驱动粗糙度 `0.76..0.94`，`Specular IOR Level = 0.12`，细粒 `Bump(strength=0.14, dist=0.0006)`。
- `M_RedLamp`：保持 `m1`（红罩 + `Emission Strength 4.0` + `Coat 0.5`）。

---

## 2. 冻结与校验
- 冻结清单与 `m1` 完全相同：源快照 `build/epochs/mid08_epoch1_clay_done.blend` sha256 不变；`51 对象 / 49 网格 / 13398 tris / 非流形 0 / 退化 0 / 6 材质名齐备`。
- 运行：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_mat_mid08.py -- mid08_m2`
- 输出：`build/samples/mid08_m2.blend` 与 6 张出图（`mid08_m2_{side,compare,oblique,close_raise,close_08,close_hatch,close_neck}.png`）。
- 不要碰 GUI Blender。汇报 ≤ 12 行：快照保存、几何冻结与 sha256 数字、6 材质节点数、三段亮度与渲染耗时、全部图路径。
