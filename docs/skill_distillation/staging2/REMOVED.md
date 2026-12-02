# S2-B 删减清单（REMOVED）

> 口径：「没抽进来」的每一行都要有去向或理由。三种去向：**延后**（下一轮做）、**合并**（功能进了别的脚本/函数）、**不收**（重复、被覆盖、或纯项目数据）。
> 记录的是「原版有的功能」与「本轮交付的差异」，不是待办清单的替代。

## 1. 延后到 S2-C（7 个脚本，功能保留，本轮不做）

| 脚本 | 覆盖的原功能 | 原位置 | 为什么这一轮不做 |
|---|---|---|---|
| `detail_tex.py` | 物体空间正交投影归一化、SDF 原语、浮雕算子、模糊倒角、RGB 通道合成 | `tools/gen_tex_*`（5 份） | 与拟合无关；主控裁定按轮次切分，S2-C 做 |
| `detail_decal.py` | 贴花层（描边文字 / 警示 / barcode / 单侧 Logo）、预览合成、自发光打包 | `tools/gen_tex_*`、`gen_tex_hull_emissive` | 同上；且 `detail_tex` 预计超 400 行，必须拆 |
| `anchor_export.py` | 求值网格 → 逐对象 bbox + 按法向过滤面 + 归一化 2D 多边形 + 1:1 底图 | `tools/export_detail_anchors.py` | 5b 的 A 步，依赖几何冻结；S2-C 与贴图一起做 |
| `rigkit.py` | 连通岛拆分、parent keep world、镜像零点体系、对称误差实测、材质坐标改写 | `tools/rig_ship.py` | 只有做可动装配才用到；S2-C |
| `decalsafe.py` | 8 连通标记、字框门禁、跨图共享翻转中心、逐字节复核 | `tools/portflip_lib.py` | 镜像单侧内容的门禁；S2-C |
| `decalbake.py` | 把 MIRROR 修改器烘成绕竖轴 180° 的真几何 + 岛/法线校验 | `tools/portflip_lib.py` | 上一条的几何侧解法；S2-C |
| `maskrender.py` | Workbench 平涂 + 透明底 + 正交相机渲剪影掩膜，并从求值网格取特征点 | `tools/measure_assemblies.py` | 剪影 IoU 的模型侧；S2-C |

## 2. 不收（有明确替代或属于项目数据）

| 原功能 | 去向 | 理由 |
|---|---|---|
| `ship_kit.cyl_x / cyl_y / cyl_z` | `meshbuild.revolve(closed=False)` | 是回转体的轴对齐特例；单独留一套会让 skill 出现两套重复 API |
| `ship_kit.local_plate / local_plate_z / local_prism / local_prism_x / cyl_local_x` | `meshbuild.box_local` / `prism` / `revolve` 的 `frame=` 参数 | 与已收原语同构，只多一个 4×4；5 份同构实现不值得留 |
| `ship_kit.audit_objects`（原样） | `eval_audit.audit_objects`（合并） | 原版与 `eval_audit.audit_object` 大面积重复；只增量 `bad_slots` 与合并 bbox，已并入 |
| `measure_assemblies.do_iou` | `silhouette_iou.compare` | IoU、多出面积、最差列/行、叠图都已覆盖；`ref_only` / `model_only` 两列的归一化值也已在该函数里 |
| `rig_ship._route_object` + `PIVOT_SPECS` | 案例篇（`case-spaceship.md`） | 对象名前缀与 15 个枢轴世界坐标是本项目数据；通用部分只留 `route_by(predicate)` 接口 |
| `gen_tex_*` 的区域常量（画布尺寸、`Y_MIN..X_MAX`、调色板） | 案例篇 | 纯项目数值；通用脚本里 `Projector` 一律无默认值 |
| `review_plan_overlay.py` 的可执行主体 | 案例篇 + `collab.md` §8 | 它是一次性的叠图脚本：常量写死在模块级、导入即执行；可复用的部分（映射与标注）在 `refcalib` / `annotate`，评审法在 `collab.md` |
| `analyze_ship_structure` 的蓝图绘制（`draw_scan` 等） | 不进 skill | 与 `ref_trace.overlay` / `variants.sheet` 能力重叠；本轮只收读数算子 |

## 3. 实现期与原计划的差异（计划里有、实现时改了做法）

| 原计划 | 实际做法 | 差异与理由 |
|---|---|---|
| `meshbuild` 自带 `triangulate_with_holes`（纯 Python 带孔三角化） | **改为注入 tessellator**：`plate_holes(..., triangulate=)`；Blender 内用 `build_bpy.mathutils_triangulator`，无 tessellator 且带孔时抛错 | 自己写的带孔三角化与原版 `tessellate_polygon` 划分不同，会让重建的网格与资产不一致——那正是要避免的「同一输入不同结果」。注入后对拍 59 例全等 |
| `poly2d.ear_clip` 按原版行为收录 | 原样收录 **+ 新增 `ear_clip_exact`** | 原版在「反折顶点恰好落在候选耳边上」时会重复覆盖（实测 L 形 4.0 vs 3.0）。按「先保留原行为」收录，修正版另立函数，差异写进案例篇 |
| `scanstruct` 的掩膜算子只按项目三条规则实现 | 改为**可组合算子**（`mask_band / mask_above / mask_below / mask_diff / mask_absdiff / combine`） | 规则本身是项目参数；组合能力才是通用的。对拍方式：用组合复原项目三条规则，要求逐像素相同 |
| `silhouette_iou` 只并入 `ref_only` / `model_only` | 实际**已有**这两项；改为并入 `extremes` / `largest_component` / `dark_blob` / `g2_compare` | 原计划的增量项已经在正式版里，真正的缺口是 G2 六特征点的**取点算子** |
| `eval_audit` 新增 `audit_objects` | 已加，并写明「填进 `accept.json` 的是 `verdict` 字符串」 | `gate.check_accept` 要求 `audits.<key>` 是 `"pass"/"fail"` 字符串；原缺口是没人说明这三个键由谁产出（`code-index.md` 的 diff 已补表） |
| 9 个脚本，单个文件按 ≤400 行把关 | 实际落地 **11 个**：`poly2d` 拆出 `polyline`（闭环 / 开放折线），`meshbuild` 拆出 `prims`（收集器 / 实体原语） | 两个模块都超过 400 行；按「闭环 vs 开放折线」「装配容器 vs 实体原语」拆，算法一行未改，对拍与自检重跑通过 |
| `detailgen` 的 `purpose` 用固定枚举 | 固定枚举 **+ `other:<一句话>`** | 主控裁定：枚举不能封闭，否则会被迫贴错标签；枚举常量 `PURPOSES` 供审计按用途统计 |

## 4. 已知未修（保留原行为，另立修复）

| 项 | 现状 | 建议 |
|---|---|---|
| `ear_clip` 在特定凹多边形上重复覆盖 | 抽取时逐位保留；`ear_clip_exact` 已验证正确 | 单独一单：把 `prism_*` 的端盖改为 `ear_clip_exact`，并在项目里重跑一遍网格对比，确认没有构件依赖旧的划分 |
| 两套像素比例尺（835 / 834 px） | 两份工具各用自己的常量；`refcalib` 要求每视图显式带比例尺 | 单独一单：统一到一种口径并重算受影响的量；本轮不改原行为 |
| 俯视中轴 214.5 / 211.0 | 两个值都在用；实测最优 213.0 | 已建的产物不回改；新工具一律显式传值。是否统一由主控裁定 |
