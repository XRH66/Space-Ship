# 08 中段侧甲模块 · 材质标杆定版说明（m6 标准服役版 / 战损变体）

> 形成：2026-11-27 01:52（America/Los_Angeles）　作者：Antigravity（材质阶段主控）
> 状态：**用户验收确认作为单构件材质标杆**，标准服役版与战损变体均已封版归档。
> 关联决策：`DECISIONS.md` D026–D031；几何基线见 `docs/MID08_v13f.md`。

---

## 1. 封版资产与实测核验

两套封版快照均基于白模封版快照 `build/epochs/mid08_epoch1_clay_done.blend` 的独立副本构建，**几何拓扑、顶点坐标、修改器与材质槽分配未做任何改动**。无头独立进程重开验证结果如下：

| 资产版本 | 阶段快照路径 | 对象 / 网格 / 三角面 | 非流形 / 退化 | 打包 4K 贴图数 | 文件 SHA-256（前 16 位） |
|---|---|---|---|---|---|
| 几何基线（白模） | `build/epochs/mid08_epoch1_clay_done.blend` | 51 / 49 / 13398 | 0 / 0 | 0 | `ac53f60ee8078b61` |
| **标准服役标杆（`m6_std`）** | `build/epochs/mid08_epoch2_textured.blend` | 51 / 49 / 13398 | 0 / 0 | 6（全 `packed`） | `34c5887a291ac5b6` |
| **战损变体标杆（`m6_damaged`）** | `build/epochs/mid08_epoch2_damaged.blend` | 51 / 49 / 13398 | 0 / 0 | 8（全 `packed`） | `6f79a6465a9d85ae` |

对应样件与代码快照：
- 样件：`build/samples/mid08_m6_std.blend`、`build/samples/mid08_m6_damaged.blend`
- 代码：`modules/mat_B0_mid08.py`（≡ `modules/versions/mat_mid08_m6.py`）、`modules/mat_B0_mid08_damaged.py`（≡ `modules/versions/mat_mid08_m6_damaged.py`）
- 贴图生成：`tools/gen_mid08_maps.py`（≡ `modules/versions/gen_mid08_maps_m6.py`）、`tools/gen_mid08_damage_maps.py`（≡ `modules/versions/gen_mid08_damage_maps_m6.py`）
- 运行器：`tools/run_mat_mid08.py`、`tools/run_mat_mid08_damaged.py`
- 成品图：`renders/sample/mid08_m6_std_{side,compare,oblique,close_*}.png`、`renders/sample/mid08_m6_damaged_{side,compare,oblique,close_scorch,close_raise,close_patch,close_neck}.png`

### 完整复现命令（Cycles OPTIX GPU）

```powershell
# 1. 生成 6 张标准 4K 几何对齐贴图与 2 张战损 4K 贴图（输出至 build/textures/）
python tools/gen_mid08_maps.py
python tools/gen_mid08_damage_maps.py

# 2. 构建标准服役标杆（从 epoch1_clay_done.blend 只读复制，校验 sha256 与几何冻结）
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_mat_mid08.py -- mid08_m6_std

# 3. 构建战损变体标杆（从 epoch2_textured.blend 只读复制，校验 sha256 与几何冻结）
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_mat_mid08_damaged.py -- mid08_m6_damaged

# 4. 送显至 GUI Blender（自动备份现场景，打开独立副本）
python tools/gui_open.py build/samples/mid08_m6_damaged.blend
```

---

## 2. 迭代演进与根因复盘（m1 → m6）

本阶段共迭代 6 轮，每一轮的改动均由上一轮实图诊断或代码探针实测驱动：

| 版本 | 做法 | 实图暴露的问题与根因 | 收敛结论 |
|---|---|---|---|
| `m1` | 6 材质纯程序化基础节点（DeepSeek 执行） | 噪波对比度弱、近景偏光滑；立面 Z 向流痕呈均匀竖条（类似木纹）。根因：`ShaderNodeTexNoise.Fac` 实际集中于 `0.32..0.68`，直接用 `MapRange(0..1)` 映射导致变化幅度被压缩至 ±2–3% | 所有 Noise 映射改用 `0.32..0.68`（SMOOTHSTEP）；取消无遮罩整面竖条流痕 |
| `m2` | 拉满 Noise 动态范围 + 用世界坐标 `ShaderNodeTexBrick` 投射科幻分块（DeepSeek 执行） | `Brick` 投射无视检修门、锁扣、螺栓位置，把装甲板切成砖墙；大尺度 Perlin 强度过大呈现发霉云团。正向收获：`M_Gunmetal` 提亮拉丝后冷金属质感成立；实测发现 3 mm 薄板（`M_White`）单独用 `AO inside` 会因射线穿透背面导致整面误判为棱边 | 彻底弃用世界坐标 `Brick`；压低大尺度云雾噪波；薄板棱损改用 `AO inside × Pointiness` |
| `m3` | 转向混合架构：纯程序化物理底材 + Python/Pillow 按 `spec.py` 坐标自产 4K 几何对齐贴图（主控直写） | 消除砖墙与发霉感，但首遍中 `08` 白字 `Pointiness` 下限 `0.505` 仍受平面三角边影响、手绘刮痕 2px 略粗；第二遍收紧 `Pointiness` 到 `0.535..0.585`、改 1px 两头渐细划痕，并按上下斜面法向加入用途分化 | 确立「程序化物理底材 + 坐标对齐 4K 贴图」混合架构（D029） |
| `m4` | 深化 5 类微观工艺 + 新增连接颈 4K 立体管线束贴图（半圆高度图 + 管间 AO + 卡箍 + 精铣亮横梁） | 连接颈 N1–N8 由纯长方体块转为可读的波纹软管、液压硬管与卡箍结构；新增 172 螺栓沉孔压痕与扭矩校验线、D6/D7/D8/D11 铭牌蚀刻、百叶尾流熏痕、蒙皮微张力与第三色小点缀。归档首版 `epoch2_textured` | 验证「数学剖面高度图 + 自遮蔽 AO + 粗糙度分化」在无几何改动下具备强立体可读性（D030） |
| `m5_damaged` | 在 `m4` 副本上无侵入叠加 4 处战损焦点 | 主立面两条大斜角激光焦痕呈对称纺锤形粗黑条，形态违背掠射物理且破坏装甲横平竖直节奏；叠板弹片偏圆滑；下护带 `REP-04` 补丁压到几何小立柱 | 删除板心对称粗黑斜纹；明确战损需遵循「入口深、尾迹衰减」物理规律 |
| **`m6_std` / `m6_damaged`** | 将连接颈同款高精度 **SDF 45° 梯形倒角高度图** 引入装甲板科幻缝隙与嵌入式结构，并同步精修战损 | 装甲表面的 45° 嵌入式检修盖板、沉头快拆锁扣、加强压筋槽与深凹微管线检修槽在侧光下形成清晰亮棱与深影；战损改为迎流前缘单向掠射 + 锯齿弹片 + 鱼鳞焊补丁 + 连接颈湿油渗漏。双版封版 | 定型为单构件标准服役与战损双标杆（D031） |

---

## 3. 核心设计思路与材质分层架构

### 3.1 材质 ID 与全船槽位映射（D028）
保持 08 模块 49 个网格既有的 6 个材质 ID 不动，由 `spec.MATERIAL_ID_MAP` 对接全船 7 槽定义：
- `M_Orange` → `M_Armor_Orange`（外板、叠板、端框、端盖、门板）
- `M_Gunmetal` → `M_Gunmetal_Frame`（骨架、肋、百叶、颈深灰块、细节金属）
- `M_LabelGrey` → `M_Steel_Exposed`（172 颗螺栓、N2/N7 亮横梁、铭牌）
- `M_White` → `M_Decal_Stripe`（`08` 编号、警示纹、白环、框铭牌白框）
- `M_Black` → `M_Rubber_Matte`（切口背板、颈芯墙、深槽、窗）
- `M_RedLamp` → `M_Emissive_Core`（航行红灯）

### 3.2 为什么采用「程序化物理底材 + `spec.py` 坐标对齐 4K 贴图」混合架构
- **程序化节点负责通用物理属性**：逐板色差（`Object Info → Random`）、大/小尺度烤漆微变化、蒙皮微张力法线（Oil-canning）、大尺度隐形 Roughness 反光差、金属拉丝、AO 外向缝脏、AO 内向凸棱冷钢磨损——这些属性与拓扑/UV无关，可跨构件直接复用。
- **`spec.py` 驱动的 4K 贴图负责结构对齐细节**：通用外部科幻贴图与程序化 `Brick` 均不感知检修门、观察窗、螺栓与切角的真实位置，必然横穿几何件。通过 Python（Pillow + NumPy）直接 `import spec` 并读取 `build/textures/mid08_geom_anchors.json`（由无头探针提取的 172 颗真实螺栓中心），可保证每一条倒角深缝、每一个快拆锁扣、每一道螺栓油渍与铭牌蚀刻都精确避让或对准真实几何，且完全可由代码复现、无外部版权依赖。

### 3.3 按结构用途、朝向与走势分化
不把整块装甲当作均质平面处理：
1. **法向 Z 朝向分化**：朝上肩斜面（`Normal.z > 0.30`）受光照与微尘沉降，明度略提（`×1.05`）、粗糙度略增（`+0.05`）；朝下护带斜面（`Normal.z < -0.30`）靠近船腹维护区，明度压深（`×0.88`）、粗糙度增加（`+0.09`）。
2. **航向 Y 走势分化**：舰首迎流前缘（`Y ∈ [-4.15, -3.45]`）叠柔和砂蚀哑光过渡；微划痕沿迎流前缘水平或顺前上长斜切 `-14°` 走势布设；百叶后方烟痕顺船尾 `+Y` 方向拉尾消散。
3. **结构功能分化**：172 颗螺栓外圈配沉孔压痕与 25% 扭矩校验漆线；检修门配 L 型角标与门锁手触细擦痕；连接颈 N1–N8 按横块位置分层布设波纹软管、液压硬管、色环、卡箍与 N2/N7 精铣减重槽。
4. **疏密节奏**：保持 70/20/10 留白原则，同色立体装甲盖板与压筋槽不改变主色调，仅靠 45° 倒角法线、沟槽 AO 与外棱细微磨损体现工业层次；第三色航空点缀（暗红/暗黄）总面积控制在 `< 0.5%`。

---

## 4. 关键数学与着色技术细节

### 4.1 免 UV 侧视归一化投影与防拉丝遮罩
所有 49 个网格 `scale = (1, 1, 1)`，Object 坐标即世界米制。贴图映射区间与 `tools/gen_mid08_maps.py` 严格统一：
- `Y ∈ [-4.25, 10.21]` → `U ∈ [0, 1]`
- `Z ∈ [-3.38, 4.24]` → `V ∈ [0, 1]`（Pillow 顶行为 `0`，写入时用 `py = (1 - V) * H` 与 Blender V 轴一致）
- 贴图节点设 `extension = 'CLIP'`，并乘以朝外法向遮罩 `out_mask = smoothstep(0.25, 0.50, Normal.x)`：+X 外立面（`Normal.x ≈ 1.0`）与上下 42° 斜面（`Normal.x ≈ 0.74`）完整生效，端面、内壁及切槽侧壁（`Normal.x ≤ 0.25`）自动归零回退至程序化底材，避免侧投影拉丝。
- 贴图加载后显式执行 `img.pack()` 打包进 `.blend`；颜色图设为 `sRGB`，高度/AO/粗糙度/金属度数据图严格设为 `Non-Color`。

### 4.2 装甲 45° 梯形倒角 SDF 浮雕（`ArmorReliefCanvas`）
为避免普通 2D 画线扁平或高斯模糊发糊，采用解析有向距离场（SDF）：
- 45° 切角矩形 SDF：`sd = max(max(|x|-hx, |y|-hy), ((|x|-(hx-ch)) + (|y|-(hy-ch)) - ch) * 0.7071)`
- 沟槽高度剖面：沟底（`|sd| ≤ core`）取低值，两侧 `bevel_w`（5–6 px）内线性爬升至板面 `0.50`，仅做 `0.6 px` 抗锯齿平滑。
- 同步导出三通道数据：
  - `R`（Height）：接入 `ShaderNodeBump(strength=0.95, distance=0.042)`，在侧光下形成清晰亮棱与深影；
  - `G`（Self-AO）：直接乘入底色，压深沟底阴影；
  - `B`（Curvature）：在倒角外棱位置以高斯窄带提取，乘中频噪波后驱动局部冷钢磨损与粗糙度降低。

### 4.3 连接颈与装甲微管线槽圆柱剖面高度图
- 单根水平管路在归一化径向坐标 `r ∈ [-1, 1]` 内使用精确半圆剖面 `h = sqrt(max(0, 1 - r^2))`；
- 波纹软管叠加沿横向 `u` 的高频正弦肋纹 `0.76 + 0.24 * (0.5 + 0.5 * sin(2π f u))`；
- 管间留 ~10% 深沟，AO 按 `0.18 + 0.82 * h^0.55` 计算；竖向金属卡箍略高于管顶并压暗两侧边线。

### 4.4 薄板棱损与战损无侵入叠加
- **薄板防穿透**：`M_White`（3 mm 厚标识）的边缘磨损采用 `AO(inside=True, dist=0.014) × smoothstep(0.535, 0.585, Pointiness) × Noise`，避免射线穿透薄板背面或平面三角边误判出斑点。
- **战损叠加架构**：`modules/mat_B0_mid08_damaged.py` 先调用 `mat_B0_mid08.apply_materials()`，再在 `M_Orange`、`M_White`、`M_Gunmetal` 的 `Principled BSDF` 输入前无侵入插入 `mid08_damage_col.png`（颜色/Alpha）与 `mid08_damage_data.png`（R=熔槽/凹坑/鱼鳞焊高度、G=金属度覆写、B=粗糙度覆写），并通过 `DAMAGE_AMOUNT`（`0.0..1.0`）统一控制战损强度。

---

## 5. 4K 贴图通道规范（`build/textures/`，4096×2048）

| 文件 | 色彩空间 | 通道定义 | 作用材质 |
|---|---|---|---|
| `mid08_tech_decal.png` | `sRGB` | RGBA：丝网微标、L 型角标、螺栓沉孔/扭矩线、铭牌蚀刻、第三色工业点缀 | `M_Orange`、`M_LabelGrey` |
| `mid08_wear_grime.png` | `Non-Color` | R=螺栓/百叶/缝下定向油渍与尾流熏痕；G=两头渐细微划痕；B=螺栓沉孔 Bump | `M_Orange`、`M_White` |
| `mid08_neck_conduit.png` | `sRGB` | RGBA：连接颈 N1–N8 管线束、波纹软管、液压硬管、色环、卡箍与亮横梁颜色 | `M_Gunmetal`、`M_LabelGrey` |
| `mid08_neck_height.png` | `Non-Color` | R=管柱/波纹/卡箍/减重槽高度；G=管间自遮蔽 AO；B=管件粗糙度分化 | `M_Gunmetal`、`M_LabelGrey` |
| `mid08_armor_relief.png` | `Non-Color` | R=45° 梯形倒角深缝/嵌入式盖板/加强压筋/微管线槽高度；G=沟槽 AO；B=倒角外棱 Curvature | `M_Orange` |
| `mid08_armor_relief_col.png` | `sRGB` | RGBA：微管线槽底管路与沉头快拆锁扣金属色（同色装甲盖板与压筋 Alpha=0） | `M_Orange` |
| `mid08_damage_col.png` | `sRGB` | RGBA（战损变体）：迎流单向掠射焦痕、热氧化边、三层崩漆、锯齿弹片、焊补板、湿黑油 | `M_Orange`、`M_White`、`M_Gunmetal` |
| `mid08_damage_data.png` | `Non-Color` | R=熔槽/凹坑/鱼鳞焊高度；G=金属度覆写；B=粗糙度覆写（湿油 `0.08` / 裸钢 `0.22` / 焦糊 `0.88`） | `M_Orange`、`M_White`、`M_Gunmetal` |

---

## 6. 代码清单与职责

| 文件 | 职责 |
|---|---|
| `tools/gen_mid08_maps.py` | 读 `spec.py` 与 `mid08_geom_anchors.json`，生成 6 张标准服役 4K 贴图（纯 Python + Pillow/NumPy） |
| `tools/gen_mid08_damage_maps.py` | 生成 2 张战损变体 4K 贴图（单向迎流掠射、锯齿弹片、鱼鳞焊补丁、湿油渗漏） |
| `modules/mat_B0_mid08.py` | 构建标准服役版 6 个材质节点树并 `pack()` 贴图；暴露 `MAT_SPEC` 与 `apply_materials()` |
| `modules/mat_B0_mid08_damaged.py` | 复用 `mat_B0_mid08.py` 并在 BSDF 前无侵入注入战损层；暴露 `DAMAGE_AMOUNT` |
| `tools/run_mat_mid08.py` | 标准版无头运行器：复制 `epoch1_clay_done.blend` → 应用材质 → 几何冻结与 sha256 断言 → Cycles OPTIX 渲染 6 图 |
| `tools/run_mat_mid08_damaged.py` | 战损版自包含无头运行器：复制 `epoch2_textured.blend` → 应用战损层 → 冻结与 sha256 断言 → 渲染 6 图（含 4 焦点特写） |

---

## 7. 已知边界与向其余 47 构件推广的适用条件

1. **纯材质浮雕的物理边界**：45° 倒角高度图和管线高度图适合次级盖板、压筋、浅检修槽和连接颈管束，但在极掠射剪影边缘不会改变真实轮廓；若需要贯通破洞、外翻撕裂金属或大型立体外挂结构，必须在几何层建模。
2. **投影方向限制**：当前 4K 贴图采用 `+X` 侧视正交投影，适用于以侧立面和 42° 斜面为主的侧甲构件；铺开到以顶面（+Z，如 `SPD` 脊柱、甲板）或正面（-Y，如 `FWD` 舰首、`CPK` 驾驶舱）为主的构件时，需切换对应主投影面（`X-Y` 或 `X-Z`）或改用局部展平 UV。
3. **局部已知细节**：`m6_damaged` 下护带 `REP-04` 补丁板位于 `x558..594`，与 `band_02` 一根细小几何立柱存在局部重叠；如需完全避开，可将补丁板水平范围微缩至两立柱之间。
4. **复用方式**：其余 47 个构件在白模封版后，可直接复用 `mat_B0_mid08.py` 的程序化物理底材参数（底色、逐件色差、AO、棱损、拉丝、粗糙度与橘皮 Bump）作为全船统一材质基线，再按构件重要度（L3 关键外露件）选择性生成对应的坐标对齐科幻浮雕与微标贴图。
