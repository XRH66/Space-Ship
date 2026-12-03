# 案例：46 m 重工星舰（照三视图还原 + 全流程交付）

> 本篇是案例篇，允许出现项目专有名词、尺寸、标识与路径；通用规则在其它篇。
> 周期 5 天，8 个总成、约 240 个对象，交付可编辑 `.blend` + 4K 成片 + 单文件分享包。
> 可信度：[已验证]（跑到交付）。数字是**当时的口径**，换项目要重定。

## 1. 参考图与分工

| 文件 | 分辨率 | 权威维度 |
|---|---|---|
| `spaceship_3view.jpg` | 1376×768 | 正交尺寸基准：侧视定 L/H，俯视定 W 与站位，正视定截面比例 |
| `Design.jpg` | 1199×584 | 3/4 主参考：立体装配关系、缝隙粗细梯队、表面设计语言 |
| `spaceship_structural_diagram.jpg` | — | 爆炸解剖：内部承力骨架、管线走向 |
| `spaceship_xray_3view.jpg`、`spaceship_xray_front_view.jpg` | — | X 光：内部环框与设备舱 |

事故：`Design.jpg` 是做到第 6 个总成之后才引入的（D034）。已按旧结构做完的件要重读设计语言，同日触发 D035/D036/D039 三轮结构大改。**教训**：开工清点全部参考，不是只清点一张图里的子图。

## 2. 尺寸锚点（C01）

- 锚定法：驾驶舱玻璃 → 座椅 → 人体尺度 → 全船。
- 第一次 48.0 m（窗高目测 40 px）；第二次 40.0 m（把玻璃内 43 px 模糊阴影判成「人影」）；第三次 **46.0 m**（实测窗高 37 px，1 px ≈ 0.05516 m）。
- 联动：H = 12.9 m、W_MAX = 19.5 m、W_BODY = 17.6 m；L/H = 3.51，与实测 3.51 吻合。
- 基准差：分析工具用 gate 映射（`Z = 6.812 − (py − 458)·0.055156`），比 `spec.z_of_px` 系统性高 **0.104 m**；两份结构分析报告的 Z 全部先减 0.104 才入 spec。
- 细节尺度不随船体缩放：螺栓 4.5 cm、主缝 30 mm、次缝 16 mm、一层叠板 120 mm 高 / 内收 80 mm。
- 噪波：1 BU = 1 m；尺度 22–32 单层驱动色阶会出现胡椒盐颗粒，改 `n_macro 0.75–1.5` + `n_micro 10–18`（D043）。

## 3. 08 标杆件（C08）

- 白模 `v1 → v13f`：`modules/versions/` 里 17 个快照（缺 v5；v8 由 v7 + 返工 3f 重建）；另有 v12b、v13b 两份只写了单、没出件。
- 材质 `m1 → m6`：m1 噪波被 `MapRange(0..1)` 压扁；m2 世界坐标 `Brick` 投射成砖墙；m3 转「程序化底材 + 坐标对齐 4K 贴图」；m4 连接颈管线；m5 战损；m6 装甲 45° SDF 浮雕 + 战损精修。
- 单件封版：51 对象 / 49 网格 / 13,398 tris / 非流形 0 / 6 张 4K 全 packed。
- 全船 `v11`：141 镜像正式网格 / 292,380 tris / 15 枢轴 / 8 总成。

## 4. 派活单与协作（S01 / S02）

- 好单子的样子（`briefs/B0_mid08_v13c.md`）：抬头引用户原话 + 「只改下面列出的，其余一律不变」；§0 根因表（看到的 / 已查实的根因）；§1 七条编号修改，每条给 `chamfer_plane` 的 co/no、切削量、断言；§2 冻结清单；§3 九条校验，任一不过不许交；§4 四张出图 + 汇报 ≤ 12 行。
- 派前 3 路只读审核（可行性 / 数值 / 漏项）：v13c 挡下 4 个阻断、v13d 挡下 5 个；v13e 跳过这一步，颈部横块飞出成「大 X」（D025）。
- 派单写「清空重写」那次（v9）把用户已认可的外观全毁了；此后冻结清单 + 分区掩膜像素差成为硬要求（D018）。
- 分轮：R0–R9b 每轮 1 个模块、3–6 项、一页单子；先写 spec 再派单；固定机位 top / side / front / oblique + 同机位叠图。

## 5. 手绘白线定稿（C02 / C03）

文字说了两轮「不要网格感」仍不收敛，用户直接在渲染图上画了 3 张白线 + 侧视 5 个红框。翻译成 4 条可编程约束：

1. 零 `X=0` 中轴纯直线：中央主甲板跨中轴整板成型，分缝退到 `|X| ≥ 0.75 m`。
2. 禁用 `+` 字交点与等分方格；全船统一 45° 硬转折连续折线。
3. 单侧不对称 Logo 共 4 处，绝不左右镜像。
4. 集装箱删 `TexWave`，改 4K SDF 冲压肋 + 缎面烤漆合金。

三级缝隙梯队（D034）：结构大缝 150–450 mm、装甲主缝 25–45 mm、微刻槽 6–15 mm；大面留白 70–75%。

## 6. 4K SDF 贴图（C01）

- 通道门禁（D045）：`R_med ∈ [120,145]`、`G_med ≥ 250`、`B_med == 0`、`col_A_med < 95`。
- 阈值两套：决策记录写 G≥250、A<95；工作记录写 G=255、A<90。抽查过的贴图全部达标，但口径没统一（审计 M3）。
- 规模：5 大区 + 08 单件 + 3 张嵌缝自发光；终版 32/32 全 packed。
- 免 UV：物体空间 `(Y,Z)` 或 `(X,Y)` 归一化正交投影 + `Normal.x` 防拉丝遮罩。

## 7. 镜像与装配（C03）

- 15 个 `PIVOT_*` + `SHIP_ROOT` + `MIRROR_ORIGIN_X0`；右舷枢轴倾转时左舷对称误差 ≤ 2 μm。
- 装配晚于材质（第 4 天才做），全部程序化材质从世界空间切回 `TexCoord.Object/Normal`（D042）。
- 左舷 `-X` 镜像后，4 个材质 7 处 `MapRange(Normal.X, 0.25, 0.50)` 归零，4K 浮雕/检修盖/连接颈消失（D049）。公式改成 `SIGN(TexCoord(MIRROR_ORIGIN_X0).Object.X) * TexCoord.Normal.X`。
- 公式仍有前提：只在部件不绕 Y/Z 旋转时成立；`Normal.X > 0.65` 也会选中左舷朝 `+X` 的内侧面（本单复测 P14）。
- 4K 成片拍的是左舷，舷号被镜像成「80」、`A1.A` 反（D052）；遮罩修好之后反字才显出来。
- 「20s 动画」在所有落盘文件里只有 40 帧 / 24 fps（约 1.67 s）；手工内容在用户的 GUI 侧，尚未渲染。

## 8. 灯光与环境（C05）

- 船体灯：15 个雕塑灯具 + 34 盏实光（12 盏探照灯）；局部体积域 + Light Linking 排除非探照光源。
- 三套 360° 环境预设：深空、雷暴云、深海裂谷；深空终版经 7 轮迭代。
- 深空终版参数：`256×128` 扁球对齐冰环赤道、4K 宏观带纹 + 3D 程序化开尔文-亥姆霍兹云带、指数衰减体积散射大气、4,500 颗环内冰粒、统一主光能量 6.8、全部相机与视口 `clip_end = 25000 m`。
- 终版分享包：34.77 MB 压缩 / 238 对象 / 32/32 packed / 0 外部库 / 10 条运动 Action / `AgX - Very High Contrast`。

## 9. 环境里的第三方插件（K5）

本机装过：Noise Nodes v0.7（Crackle / Streaks / Scratches / Dent 等）、Node Wrangler、Ramp Generator、Hot Node、NodePreview、LightPainter、Render Raw、Quad Remesher、Bool Tool、Edit Mesh Tools、Fill Mesh，以及 BlenderHub / DSH 桥接。

- 交互调材质时用第三方噪波节点省事；**交付文件与构建脚本不留任何第三方节点**，看中的效果用内置节点复现。
- `Render Raw` 会改色彩管理并残留外部 `.blend` 库；外发前必须剥离并恢复原生链路。
- 插件清单只对本机有效；换机器按 `addon_utils.modules()` 重新探明。

## 10. 记录与实物不符的一处（D048）

D048 记录「视口优化」时写了三个属性：`use_compositor='CAMERA'`、`preview_pixel_size='2'`、视口 `texture_limit='2048'`。4.5.12 实测：

- `render.use_compositor` 不存在（只有 `render.use_compositing` 布尔）；
- `cycles.preview_pixel_size` 不存在；
- `View3DShading.texture_limit` 不存在（纹理限制在 `preferences.system.gl_texture_limit`，枚举 `CLAMP_2048`）。

**教训**：决策记录里的 API 名称也要过探针。当时「觉得生效了」的写法，可能只是没报错。正确写法见 `blender-api.md` §4。

## 11. 事故 → 通用规则对照

| 事故 | 通用规则 |
|---|---|
| 玻璃阴影判成人影，尺寸 48→40→46 | `SKILL.md` §1 证据三分；`scale-up.md` §1 锚点声明 |
| 截面矩形像砖（v2） | `SKILL.md` §4 截面先于板面 |
| 「凡转折必切角」过度套用 | `scale-up.md` §1 规则写适用范围 |
| v9「清空重写」毁外观 | `collab.md` §3 冻结清单 + 掩膜像素差 |
| 颈部「大 X」 | `collab.md` §2 派前探针 |
| 四个舱体同款百叶 | `scale-up.md` §3.4 反同质化 |
| 中途引入主参考 | `scale-up.md` §4 参考清点 |
| 伪圆弧拟合 | `SKILL.md` §3 先分件后拟合 |
| 单侧遮罩归零 / 左舷反字 | `animated-assets.md` §2–3；`detail-maps.md` §3 |
| 装配晚于材质 | `animated-assets.md` §0 |
| 20s 动画只有 40 帧 | `animation-delivery.md` §1 |
| 打包参数与 README 不符 | `animation-delivery.md` §3–4 |
| 源码重建不出标杆材质 | `animation-delivery.md` §4 冷重建 |
| 归档后 17 处断链 | `scale-up.md` §3.6 路径解析器 |

## 11b. 「用途驱动」从哪来（总原则 7）

- 用户 2026-11-26 定的硬规则「功能可读性」：每个零件答三问（干什么、为什么在这、怎么固定），答不上来就删；复杂度 = 装配链深度。项目里落成每个构件一行注释 `# 功能 | 位置依据 | 装配方式`（项目 `docs/BUILD_CONVENTIONS.md` §4c）。
- 细节：四个相邻舱体被套同款「切角框 + 百叶」模板，用户叫停，改为按功能语义分化造型语言，格栅只出现在参考里确有散热 / 进气的 1–2 处（D033）。
- 材质：用户看 `m2` 后要求「按结构用途、走势、造型分化」——朝上斜面受光微褪、朝下护带偏深、迎流前缘集中划痕（D029）；全船深灰按功能拆 5 档（D043）；战损按成因叙事而非对称装饰纹（D031）。
- 合并时漏掉了这条统一原则，只留下三处零散句子；2026-11-30 用户指出后补为总原则 7，并改了拆件依据与八问①。

## 11c. S2 算法沉淀：实测与发现

### 俯视对称轴：三个值都不对，实测是 213.0

同一张参考图在项目里出现过三个俯视中轴常量：`214.5`（`analyze_ship_structure.py`、`measure_assemblies.py`）、`211.0`（`compute_curvature_spec.py`、`review_corner_check.py` 与 `review_plan_overlay.py` 的 `T()`）、`207`（`gate/assemblies.json` 早值）。用 `measure_assemblies.view_mask` 取俯视掩膜后扫描：

| 候选轴 py | 掩膜与自身镜像的 IoU |
|---|---|
| **213.0（最优）** | **0.967** |
| 212.5 | 0.967 |
| 214.5 | 0.959 |
| 211.0 | 0.959 |
| 207 | 0.917 |

- 扫描范围 195–230 px、步长 0.5 px；掩膜阈值 26、`min_area` 900（与 `view_mask` 默认一致）。
- 逐列取上下缘中点，中位数为 214.0（IQR 212–214，833 列）——比最优轴偏 1 px，仍是可用的交叉复核，不能当定值。
- **结论**：211.0 与 214.5 对称地落在最优轴两侧，各偏约 2 px ≈ 0.1 m；207 明显错。已按这两个值做出来的产物**不回改**（在尺寸链容差内）。
- 工具化：`scripts/refcalib.py` 的 `mirror_axis(mask, lo, hi, step=0.5, row0=0)`；中轴常量在该脚本里**必填、无默认**。

### 两套像素比例尺

- `analyze_ship_structure.py`：`M_PER_PX = 0.055156`，即全长按 **835 px** 换算。
- `measure_assemblies.py`：`PX_M = 834 / L`，即全长按 **834 px** 换算。
- 差 0.12%。单次读数上只有微米级，但两种工具的结果互证时会出现「对不上但很小」的差值，容易被当成浮点噪声放过。抽取后由每个 `View` 显式带上自己的比例尺，不再共用一个常量。

### `ear_clip` 在凹多边形上会重复覆盖

原版 `ear_clip` 的包含判定是严格的（`> eps`），因此**恰好落在候选耳边上**的反折顶点不会被判为「在内部」。实测：L 形六边形（真面积 3.0）被切成面积和 4.0 的三角形组；共线的星形（真面积 7.0）得到 13.0。U 形、一般星形正常。

- 抽取时**逐位保留原行为**（对拍 104 例全等），另提供 `ear_clip_exact`（闭式包含判定 + 无耳时的回退），四个测试形状面积全部正确。
- 影响面：`prism_*` 的端盖三角化。截面是凸的或只有一般凹形时不受影响；截面里存在「反折顶点恰好与某条对角线共线」时才触发。
- **项目实测影响面**（主控探针，2026-11-30）：全船 8 个模块从源码无头重建（141 个对象，不保存），`ear_clip` 共调用 1100 次，面积不符 6 次——全部是 `prism_z` 的同一个 12 点 H 形截面（约 0.24 × 0.18 m，3 个站位 × 上下两盖），三角形面积和比真面积多 65%，即两个凹口被端盖盖住；`ear_clip_exact` 6/6 正确。封版几何未回改。
- 未修 `prism_*` 本身：改算法会改变已有构件的网格，按「行为不许变」留到单独一单。

### 原函数 → 新脚本对照（S2-B 已落地部分）

路径只写文件名与函数名，不写行号（行号随项目演进过期）。

| 原位置 | 原函数 / 类 | 新位置 |
|---|---|---|
| `modules/ship_kit.py` | `area2`、`dedupe_poly`、`chamfer_rect`、`ear_clip`、`clip_half_2d`、`clip_z` | `scripts/poly2d.py` 同名（+ `ear_clip_exact`） |
| `modules/ship_kit.py` | `offset_path`、`clip_path_z`、`_seg_dist_pt` | `scripts/polyline.py`：`offset_path`、`clip_path_z`、`seg_dist` |
| `modules/ship_kit.py` | `SB`、`box`、`lbox`、`lbox2` | `scripts/meshbuild.py`：`Collector`、`box`、`box_local` |
| `modules/ship_kit.py` | `prism_x/y/z`、`plate_holes_x`、`lathe_x`、`revolve_z`、`ring_plate` | `scripts/prims.py`：`prism_x/y/z`、`prism`、`plate_holes`、`lathe_open`、`revolve_closed`、`ring_plate` |
| `modules/ship_kit.py` | `SectionXZ` | `scripts/sectionkit.py`：`ConstantSection` |
| `modules/ship_kit.py` | `hex_head`、`hex_frustum`、`gen_round_cap`、`gen_ring_bolt`、`gen_ring_decal`、`gen_louver`、`gen_slot`、`gen_label`、`gen_label_framed` | `scripts/detailgen.py`：`hex_head`、`hex_frustum`、`round_cap`、`ring_bolt`、`ring_decal`、`louver`、`slot`、`label`、`label_framed`（均带 `purpose`） |
| `modules/ship_kit.py` | `add_bevel`、`finish`、`extrude_y/x/z`、`surface_patch` | `scripts/build_bpy.py`：`add_bevel`、`finish`、`extrude`、`surface_patch`（+ `mathutils_triangulator`） |
| `modules/ship_kit.py` | `union_objects`、`cut`、`intersect_obj`、`chamfer_plane`、`polytope_from_planes`、`clip_to_poly_x/z` | `scripts/boolops.py`：`union`、`cut`、`intersect`、`chamfer_plane`、`polytope_from_planes`、`clip_to_silhouette` |
| `modules/ship_kit.py` | `build_bvh`、`bvh_overlap_pairs`、`raycast_frame` | `scripts/meshquery.py` 同名（`raycast_frame` 返回 16 元组） |
| `modules/ship_kit.py` | `audit_objects` | `scripts/eval_audit.py`：`audit_objects(objs)`（并入） |
| `tools/analyze_ship_structure.py` | `px_to_y_top`、`y_to_px_top`、`px_to_x_top`、`x_to_py_top`、`px_to_y_side`、`y_to_px_side`、`px_to_z_side`、`z_to_py_side`、`px_to_x_front`、`x_to_px_front`、`px_to_z_front`、`z_to_py_front` | `scripts/refcalib.py`：`Channel` / `View` |
| `tools/analyze_ship_structure.py` | 颜色掩膜、逐列扫描、游程投票、峰值 | `scripts/scanstruct.py`：`mask_*` / `combine`、`column_edges`、`edge_vote`、`peaks_1d` |
| `tools/measure_assemblies.py` | `world_from_pixel`、`t_of_px`、`z_of_px`、`y_of_t` | `scripts/refcalib.py`：`View` / `Channel` |
| `tools/measure_assemblies.py` | `view_mask`、`clean_mask`、负 X 折叠 | `scripts/scanstruct.py`（掩膜算子）+ `refcalib.fold_interval` |
| `tools/measure_assemblies.py` | `g2_reference` 的六特征点 | `scripts/silhouette_iou.py`：`extremes`、`dark_blob`、`g2_compare`（并入） |
| `tools/review_corner_check.py` | `rdp`、`yv_side`、`yv_top` | `scripts/scanstruct.py`：`rdp_keep`；`refcalib` 的 `View` |
| `tools/export_detail_anchors.py` | `collect_polys`、`draw_guide` | `scripts/anchor_export.py`：`Projection`、`collect_polys`、`draw_guide` |
| `tools/gen_tex_top_fwd.py`、`gen_tex_top_spd.py`、`gen_tex_side_eng.py`、`gen_tex_side_cargo.py`、`gen_tex_side_fwd_pod.py` | 投影、`poly_sdf` / `seg_distance` / `obox_d`、`groove/slot/louver/rivet/pad_up`、模糊/曲率、通道写图 | `scripts/detail_tex.py`：`Projector`、`polygon_sdf`、`segment_distance`、`oriented_box_sdf`、`relief_*`、`gaussian_soft`、`binomial_blur5`、`curvature_from_height`、`two_scale_difference`、`Channel`、`compose_rgb` |
| `tools/gen_tex_top_fwd.py`、`gen_tex_side_eng.py`、`gen_tex_side_cargo.py`、`gen_tex_top_spd.py`、`gen_tex_side_fwd_pod.py` | 描边文字/chevron/警示条/条码/单侧 Logo、预览 | `scripts/detail_decal.py`：`tracked_text`、`fitted_text`、`chevron`、`hazard_strip`、`hazard_indexed`、`barcode_block`、`logo_layer`、`preview_composite` |
| `tools/gen_tex_hull_emissive.py` | `_save_emissive` core+halo | `scripts/detail_decal.py`：`pack_emissive` |
| `tools/rig_ship.py` | `_split_mesh_by_islands`、`_parent_keep_world`、镜像零点、对称实测、`_lock_materials_to_object_space`、`_route_object` | `scripts/rigkit.py`：`split_mesh_by_islands`、`parent_keep_world`、`setup_mirror_origin`、`bind_mirror`、`symmetry_error`、`lock_materials_to_object_space`、`route_by`（`PIVOT_SPECS` 留在本篇） |
| `tools/rig_ship.py` | 枢轴证据 / 行程干涉（原版没有；SK1 冷读新增） | `scripts/rigcheck.py`：`pivot_report`、`sweep_interference` |
| `tools/portflip_lib.py` | `_components`、`gate_box/rect/image`、`resolve_centers`、`apply_flips`、`verify_port_texture` | `scripts/decalsafe.py`：`components`、`gate_*`、`resolve_centers`、`apply_flips`、`verify_texture`、`flip_image` |
| `tools/portflip_lib.py` | `bake_port_readable` | `scripts/decalbake.py`：`bake_mirror_rotation`（项目断言变 `expected=`） |
| `tools/measure_assemblies.py` | `render_model_masks` | `scripts/maskrender.py`：`setup_workbench`、`render_views`、`feature_points` |

**S2-C 已落地**：`anchor_export.py`、`detail_tex.py` + `detail_decal.py`、`rigkit.py`、`decalsafe.py` + `decalbake.py`、`maskrender.py`。未收的区域美术、项目调色板与常量见抽取工作的删减清单（项目仓库 `docs/skill_distillation/staging3/REMOVED.md`），项目值见下节。


### 11c-1 S2-C 项目专有数据

#### 15 个枢轴（`rig_ship.PIVOT_SPECS`）

| 枢轴 | 集合 | 世界坐标 | 显示大小 |
|---|---|---|---|
| `PIVOT_HULL_CORE` | `01_HULL_CORE` | (0.00, 0.00, 0.00) | 1.5 |
| `PIVOT_SPD_DOCK_RING` | `01_HULL_CORE` | (0.00, -7.50, 5.65) | 1.2 |
| `PIVOT_CPK_CANOPY` | `02_COCKPIT` | (0.00, -19.50, 2.95) | 1.2 |
| `PIVOT_FWD_SENSOR` | `02_COCKPIT` | (0.00, -18.50, 0.30) | 0.7 |
| `PIVOT_FWD_AUX_POD` | `02_COCKPIT` | (3.30, -16.45, -1.35) | 0.8 |
| `PIVOT_POD_A1A` | `03_POD_A1A_FWD` | (4.35, -13.00, 0.00) | 1.4 |
| `PIVOT_WAIST_UPPER` | `04_WAIST_CARGO` | (4.35, -7.00, 1.75) | 1.0 |
| `PIVOT_CARGO_01` | `04_WAIST_CARGO` | (5.55, -8.10, -1.95) | 0.9 |
| `PIVOT_CARGO_02` | `04_WAIST_CARGO` | (5.55, -4.20, -1.95) | 0.9 |
| `PIVOT_CARGO_03` | `04_WAIST_CARGO` | (5.55, -0.40, -1.95) | 0.9 |
| `PIVOT_MID_08` | `05_MID_08` | (7.25, 2.50, 0.40) | 1.6 |
| `PIVOT_ENG_A1A` | `06_ENG_CLUSTER` | (6.25, 17.50, -0.25) | 1.6 |
| `PIVOT_ENG_UPPER` | `06_ENG_CLUSTER` | (4.89, 16.50, 4.48) | 1.3 |
| `PIVOT_ENG_LOWER` | `06_ENG_CLUSTER` | (4.65, 16.00, -3.10) | 1.2 |
| `PIVOT_LDG_FWD` | `07_LANDING_GEAR` | (0.00, -14.20, -3.30) | 1.2 |

#### 贴图画布常量

| 图 | W×H | u 轴 / 范围 | v 轴 / 范围 | v 翻转 | guide |
|---|---|---|---|---|---|
| `top_fwd` | 4096×2048 | Y −23.0..8.4 | X −6.8..6.8 | 否 | 2048×1024 |
| `top_spd` | 4096×1024 | Y −11.5..22.0 | X −4.2..4.2 | 否 | 2048×512 |
| `side_fwd_pod` | 4096×2816 | Y −17.5..−5.0 | Z −3.5..5.2 | 是 | 2048×1408 |
| `side_cargo` | 4096×2816 | Y −10.0..1.6 | Z −4.5..3.4 | 是 | 2048×1408 |
| `side_eng` | 4096×3328 | Y 10.2..23.2 | Z −3.5..7.0 | 是 | 2048×1664 |

#### 调色板要点

| 图 | 关键色 |
|---|---|
| `top_fwd` | 分块色 (238,122,44,34) / (156,58,20,30) / (240,124,46,36) / (235,118,42,34) / (152,54,18,32)；墨色 (24,25,28,228)，副墨 (34,35,38,195) |
| `top_spd` | TITAN (76,82,92)、TITAN_HI (96,103,114)、CARBON (24,26,30)、CARBON_SOFT (38,41,47)、WARM (52,48,46)、WARM_HI (68,62,58)、ORANGE (185,76,22)、HEAT (16,16,18) |
| `side_fwd_pod` | BASE_ORANGE (0.742,0.376,0.138)、STEEL (0.112,0.128,0.148)；贴花 DARK (20,21,23,246)、MID (30,31,33,232)、LIGHT (240,238,232,165) |
| `side_cargo` | STENCIL (214,219,212)、YELLOW (172,140,44)、BLACK (26,27,25)、DARKINK (34,36,33)；底板色按 `PAL` 6 行分箱 |
| `side_eng` | 12 色索引：0 (36,38,41)、1 (62,67,74)、2 (46,49,52)、3 (186,78,26)、4 (166,68,22)、5 (96,101,109)、6 (79,83,90)、7 (86,91,98)、8 (70,74,81)、9 (58,62,69)、10 (53,57,64)、11 (23,24,26) |
| 自发光 | AMBER_CORE (255,195,78)、AMBER_HALO (255,130,22) |

#### 贴花审美规则（手绘白线定稿）

| 规则 | 适用范围 | 反例 |
|---|---|---|
| 零 `X=0` 中轴纯直线；中央主甲板整板跨中轴，分缝退到 `abs(X) ≥ 0.75 m` | 甲板/装甲的大面装饰缝 | 对接环、两半必须分离的机构缝：中轴缝是功能缝，保留 |
| 禁用 `+` 字交点与等分方格；统一 45° 硬转折连续折线 | 装饰性分缝与浮雕轮廓 | 真实检修口/舱门的矩形框：直角是功能边，不套此条 |
| 单侧不对称 Logo 共 4 处，绝不左右镜像 | 贴花层（Logo、编号、方向纹饰） | 两侧都必须读的安全警示/疏散标识：成对出现，不按单侧处理 |
| 大面留白 70–75%；缝隙三级：结构大缝 150–450 mm、装甲主缝 25–45 mm、微刻槽 6–15 mm | 主装甲与大面 | 检修密集区/散热舱可局部超密度；不要把全船都压到同一留白率 |

## 11d. 材质：AgX 外观校准值与项目契约

> 来源：反重力的材质方法记录（2026-12）。以下是本案例在 Blender 4.5 Cycles、AgX 视图变换下反复出图调出来的**外观值**，不是物理基线。
> 通用层的物理边界见 `materials.md` §1 ⑧ 与 `mechanisms/_pbr_table.md`。新项目不要直接抄。标签：[已验证：仅飞船案例]。

**起手值（线性）与通用层的写法**：

| 功能档 | 底色 | 金属度 | 粗糙度 | 涂层 / 高光 | 通用层怎么写 |
|---|---|---|---|---|---|
| 工业缎面烤漆 | 橙 0.375 / 0.084 / 0.023（双温微混） | 0.10，磨棱升 0.92 | 0.32–0.48，污处 0.68 | Coat 0.16–0.50 / Rough 0.20–0.24，磨损处 0 | 漆层金属度 0，磨穿处露金属 1 |
| 哑光深炭战术漆 | 0.092 / 0.102 / 0.118 – 0.128 / 0.136 / 0.150 | 0.26，棱磨 0.85 | 0.40–0.58 | — | 深色漆（电介质）+ 棱磨露金属 |
| 重工铸钢骨架 | 0.050 / 0.048 / 0.046 – 0.078 / 0.074 / 0.070 | 0.85 | 0.44–0.66 | — | 暗色氧化层或积垢盖在铸钢上 |
| 缎面烤漆合金箱体 | 0.048 / 0.056 / 0.062 – 0.072 / 0.080 / 0.086 | 0.56 | 0.34–0.48 | — | 漆层 + 亚像素露金属；或纯漆 |
| 冷钛 / 阳极氧化管线 | 0.155 / 0.168 / 0.188 – 0.228 / 0.240 / 0.258 | 0.92 | 0.20–0.36 | — | 金属 1 + Coat 膜（`metal_anodized`） |
| 重磨耗防滑黑铁 | 0.036 / 0.038 / 0.042 – 0.058 / 0.060 / 0.064 | 0.78 | 0.34–0.70 | — | 深色表层 + 磨耗处露铁 |
| 隔热腔 / 哑光橡胶 | 0.010 / 0.010 / 0.012 | 0 | 0.78–0.94 | Specular IOR Level 0.08 | 艺术压反光；物理上电介质 F0 约 4%，对应 0.5 |
| 熏黑防弹玻璃 | 0.07 / 0.11 / 0.14 | 0.02 | 0.03–0.09，战损 0.16 | IOR 1.52 / Transmission 0.76 / Alpha 0.34 / Coat 0.65 | — |
| 湿油 / 干炭 | 油 0.035 / 炭 0.020 | 油 0.14 / 炭 0.04 | 油 0.08–0.09 / 炭 0.84–0.90 | 油 Coat 0.65 / 炭 0 | 金属度 0；靠粗糙度和清漆区分干湿 |

中间金属度在这里是「漆层和金属在亚像素尺度混合」的外观近似，加上 AgX 压高光的补偿。换视图变换或换资产，要按 `materials.md` §1 ⑧ 重做。

**网格与契约实例**：
- **薄板 AO 防穿透**：`AO(inside=True, dist=0.014) × MapRange(Pointiness, 0.535, 0.585) × Noise(Scale=16)`。首遍用 0.505 时平面三角边仍出斑。Pointiness 依赖网格密度与三角化，这组阈值只对这套网格成立；通用做法见 `material-recipes.md` §5。
- **数据贴图通道契约**：R 中位数 ∈ [120, 145]、G ≥ 250、B == 0、A < 95。这是 `texture_gate.py` 的一份契约实例。
- **噪波映射区间**：本案例统一用 0.32–0.68。通用做法按实测分布取 5%–95% 分位（`material-recipes.md` §6）。
- **细节绝对分档**（46 m 载具）：结构大缝 150–450 mm、装甲主缝 25–45 mm、微刻槽 < 15 mm；超过约 8 m³ 的实心块要拆分件。通用层按资产特征尺寸换算（`semantics-details.md` §5）。
- **固定角划痕**：侧甲划痕用固定 `Mapping` 角（0°、−14°）。这是「平板上走势场为常量」的特例，只适用于单一平面且方向已知；曲面、回转件改用 `flow-fields.md`。

**随机幅度**（本案例调出来的，跨资产未验证）：

| 类别 | 可随机 | 锁死 |
|---|---|---|
| 工业烤漆大板 | 逐件明度 / 色温 ±5–6%；粗糙度 ±0.07；微划痕角度抖动 ±7°、段偏 ±3° | 主漆色相、警示色、45° 折线主角度、中轴大板对称格局 |
| 裸金属 / 骨架 / 管线 | 逐件明度 ±8%；拉丝粗糙度 0.20–0.36；微弱热氧化斑 | 管线色环编码、拉丝轴向。原记录写「金属度底线 ≥ 0.85」，通用层改为导体金属度 1 |
| 螺栓与油污 | 漏油触发 55%；油痕长 26–120 px（4K 贴图像素）；25% 螺栓带扭矩校验漆线 | 螺栓阵列位置、沉孔规格 |
| 战损与擦伤 | 崩边高频扰动、微倾角、淡烟晕边缘 | 叙事焦点选址（不压 `08`、`A1.A` 和驾驶舱视线）、主掠射方向、75% 留白 |

**镜像侧文字（PORTFLIP，D049 / D052）**：
- 单侧徽标只投右舷，加 `Normal.X > 0.65` 遮罩，左舷留素；
- 两侧都要读的编号（`08`、`A1.A`）：按物体空间法线 `nx < 0`（`PORTFLIP_FACTOR`）用 `ShaderNodeMix` 切到预先翻正的 `*_port.png`；
- 镜像侧的单向法线遮罩写成 `SIGN(MIRROR_ORIGIN_X0.X) × TexCoord.Normal.X`，否则左舷被归零隐身（D049）。
- 通用默认仍是 `decalbake.bake_mirror_rotation` 烘真拷贝（`detail-maps.md` §3）；PORTFLIP 是不想拆镜像时的备选。

## 12. 数字速查

| 项 | 值 |
|---|---|
| 船体 | L 46.0 m / H 12.9 m / W_MAX 19.5 m |
| 比例尺 | 1 px ≈ 0.05516 m |
| 总成 / 对象 | 8 / 约 240（终版 238） |
| 白模 | 141 镜像网格 / 292,380 tris / 0 非流形 |
| 标杆单件 | 51 对象 / 13,398 tris |
| 贴图 | 32/32 packed（终版） |
| 分享包 | 34.77 MB / 0 外部库 / 10 Action |
| 4K 成片 | 3840×2160 |
| 动画 | 40 帧 / 24 fps（落盘口径） |
