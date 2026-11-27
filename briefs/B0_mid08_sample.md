# 派活单 B0 · 08 侧模块小样（MID_plate 重做）

你是执行者。设计已经定好，你只负责**照单实现、自测、出图**。单子里没写的不要加，写了的不要省。拿不准就在汇报里写出来，不要自己发挥。

## 必读（动手前读完）
1. `spec.py` —— 所有数值的唯一来源，重点 `MID08`、`STANDARD`、`HUMAN`、`BEVEL_TIERS`
2. `docs/BUILD_CONVENTIONS.md` §1 坐标、§2 命名、§4 几何、§4b 小件不成方块、§4c 功能可读性、§5 材质槽
3. `DECISIONS.md` 的 D007（叠板绝对尺寸）、D008（分缝规则）、D009（模块接口）
4. 参考核对图：`gate/crops/MID_plate_read.png`（青框 = 实测外框，黄线 = 缝与特征的位置）

## 交付三个文件（只许写这三个 + 输出目录）
- `modules/mod_B0_mid08.py`：只提供 `build(ctx)`，返回创建的对象名列表。不清场景、不出图、不存文件
- `tools/run_module.py`：通用运行器（以后每个构件都用它），命令行 `blender -b --factory-startup --python tools/run_module.py -- <模块路径> <输出名>`。做：清空场景 → 建集合 → 调 `build(ctx)` → 审计 → 出图 → 存 `build/samples/<输出名>.blend` → 打印一行 `DSH_RESULT {json}`
- 输出图放 `renders/sample/<输出名>_*.png`

`ctx = {'spec': spec, 'collection': <Collection>, 'side': 'R', 'batch': 'B0'}`。可以 import：bpy、bmesh、math、random、mathutils、numpy、spec，以及 `C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts` 下的原语（parts / support / arrange / facets 等，先读它们的 docstring 再用）。

## 坐标
船头 -Y，Z 向上，只建 +X 侧。`Y = spec.y_of(t)`。模块外侧面在 `X = MID08['x_out']`，向内深 `MID08['depth']`。主体 Y 从 `y_of(t0)` 到 `y_of(t1)`，Z 从 `z_bot` 到 `z_top`。

## 构造清单（由内到外，按这个顺序建，每件一个独立对象）

| # | 对象名 | 是什么 | 尺寸 / 位置（全部从 spec 取） | 材质槽 |
|---|---|---|---|---|
| 1 | `MID_frame_01` | 结构内箱（深灰承力层），缝里露出的就是它 | 主体外框每边内缩 `armor_t`，外侧面后退 `armor_t` | `M_Gunmetal_Frame` |
| 2 | `MID_armor_top_01` | 顶部装甲板：外侧面 z ∈ [seam_stripe_z, z_top] 那一段 + 整个顶面，**顶外棱圆角 r = top_round_r** | 厚 `armor_t`；与相邻板留 `seam_main` 缝 | `M_Armor_Orange` |
| 3 | `MID_armor_mid_01` | 中带装甲板：z ∈ [seam_band_z, seam_stripe_z] | 同上 | `M_Armor_Orange` |
| 4 | `MID_armor_band_01/02` | 下部护带两块：z ∈ [z_bot, seam_band_z]，在 `seam_band_t` 处竖缝分开 | 同上；底面向内包 0.4 m | `M_Armor_Orange` |
| 5 | `MID_armor_front_01` | 前端面板（朝 -Y），前外竖棱切角 `front_chamfer` | 厚 `armor_t` | `M_Armor_Orange` |
| 6 | `MID_raise_01` | 凸起叠板：t ∈ [t0+0.3m, raise_t1]，z ∈ [raise_zbot, z_top−0.35m]，**后上角 45° 切角**（切角边长 = 板高 15%） | 梯形：高 `stack1_h`，每边水平内收 `stack1_in`（D007）；整块不切缝 | `M_Armor_Orange` |
| 7 | `MID_hatch_01` | 内凹检修盖：在 `hatch_t × hatch_z` 范围内，盖板下沉 `hatch_sink`，四周 `seam_sub` 缝；盖上：上部一个横向深色观察窗（宽 70%、高 25%，凹 30 mm）、两个圆形快拆锁（φ 90 mm，凸 20 mm，左侧上下各一）、四角 M16 螺栓 | 盖板厚 `armor_t_min` | 盖 `M_Armor_Orange`，窗 `M_Gunmetal_Frame`，锁/螺栓 `M_Steel_Exposed` |
| 8 | `MID_stripe_01` | 警示 V 形纹（`>>>>>>`，尖朝 -Y）：11 个 V 形薄板，沿主缝上方一条，t ∈ stripe_t，带高 0.32 m，下沿离缝 0.06 m | 厚 `decal_t`，贴外侧面 +0.5 mm | `M_Decal_Stripe` |
| 9 | `MID_number_01` | 「08」两个字形薄板（0 带斜杠，方角字体，笔画宽 = 字高 18%） | t ∈ num_t，z ∈ num_z；厚 `decal_t` | `M_Decal_Stripe` |
| 10 | `MID_collar_01` | 主体与端盖之间 1.1 m 暗隙里的连接颈：深灰方管 + 5 道环形加强肋（肋厚 60 mm、凸 50 mm） | Y ∈ [y_of(t1), y_of(cap_t0)]，截面比主体每边小 0.5 m | `M_Gunmetal_Frame` |
| 11 | `MID_cap_01` | 端盖：圆角方箱，Y ∈ [y_of(cap_t0), y_of(cap_t1)]，Z 比主体上下各缩 0.3 m，四条竖棱圆角 r 0.35 m；外侧面前缘一条竖向警示斜纹（宽 0.22 m，8 段黑白） | 厚 `armor_t` 壳 + 内部深灰 | 壳 `M_Armor_Orange`，纹 `M_Decal_Stripe` |
| 12 | `MID_fastener_01` | 紧固件（单对象，可用实例）：沿每条主缝两侧，距缝 0.10 m，间距 `bolt_pitch`；**只在缝两侧，不铺满板面** | M16 六角头 `bolt_M16_head`，凸 12 mm | `M_Steel_Exposed` |
| 13 | `MID_lift_01` | 吊装环 2 个：顶面上，重心两侧对称，间距 = 模块长 50% | 内径 `ring_d`，座板 0.22×0.16 m | `M_Steel_Exposed` |

每个构件在代码里写一行注释：`# 功能 | 位置依据 | 装配方式`。

## 硬规则
- 缝是**真实几何留缝**（板与板之间留空），宽 `seam_main` / `seam_sub`，缝底能看见 `MID_frame_01`。不许在板面画线或加一层假缝
- 侧面缝只有：stripe 主缝、band 主缝、band 竖缝、检修盖四周。**不许再加别的缝**，不许网格化
- 所有板有真实厚度。可见外棱挂 `BEVEL`（主板 `BEVEL_TIERS['medium']`、小件 `small`/`tiny`，段数 3，limit_method='ANGLE'）+ `WEIGHTED_NORMAL`，**修改器不应用**
- 台阶高 ≥ 2.5 × 倒角宽（凸起板 120 mm 对 35 mm 倒角满足；薄标识板不挂 bevel）
- 不许出现单子之外的件：不加把手、脚踏、百叶、灯、接口盒、随机检修盖
- 随机数一律固定 seed（本单其实不需要随机）

## 自测（run_module.py 做，结果进 DSH_RESULT）
1. 每个对象：非流形边数、面积 < 1e-6 的退化面数（求值后网格）、材质槽是否都已赋值、三角面数
2. 整体包围盒，与 spec 期望对比：Y 长、Z 高、X 外侧面位置，偏差 ≤ 0.02 m（圆角/凸起件除外，写明）
3. 重叠检查：标识（8、9）与紧固件（12）、检修盖（7）两两包围盒不相交
4. 可见性：从 +X 方向、在外侧面网格上均匀打 400 条射线，统计命中 stripe / number / hatch / raise 的比例，各自应 ≥ 85%（被谁挡住要写出来）

## 出图（Cycles，必须显式开 OPTIX，见 AGENTS.md「环境」；128 spp + 降噪；1920×1080）
- 正交三视：`_side`（相机在 +X 看 -X，框住模块全长）、`_top`、`_front`（相机在 -Y）
- `_oblique`：前上 3/4 透视
- `_close`：凸起板后上切角 + 检修盖 的近景（能看清梯形边坡和缝底深色层）
- 灯光：太阳光（强 3，从前上方 45°）+ 世界灰 0.35，金属不能发黑
- 材质颜色按 `docs/MID_PLATE_SPEC.md §七`（主装甲 0.665/0.238/0.046，结构 0.058/0.058/0.066，标识 0.78/0.77/0.74，裸钢 0.44/0.44/0.46 金属 1 粗糙 0.3）

## 执行方式
`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B0_mid08.py mid08_v1`
不要碰 GUI Blender，不要写 `build/autosave/`。报错就改到能跑，同一个错误改两次还不行就停下汇报。

## 最终只回复（不超过 25 行）
- 交付文件路径
- DSH_RESULT 的关键数字（对象数、总三角面、非流形/退化合计、包围盒偏差、四项可见率）
- 出图路径
- 「这件哪里可能有问题」：至少 2 条，不许只报好消息
