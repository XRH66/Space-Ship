# diff：`references/case-spaceship.md`（改篇，1 节新增 + 1 张对照表）

> 目标：正式版 `case-spaceship.md`（131 行，§1–§12）。案例篇允许出现项目名词、尺寸与路径。
> 插入位置：`## 11b. 「用途驱动」从哪来（总原则 7）` 之后、`## 12. 数字速查` 之前。

---

## Hunk 1：新增 `## 11c. S2 算法沉淀：实测与发现`

**锚点**：`## 12. 数字速查` 之前

```markdown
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

**延后到 S2-C**：`export_detail_anchors.py`、`gen_tex_*`（5 份）、`rig_ship.py`、`portflip_lib.py` 的抽取（见抽取工作的删减清单）。

```

---

## 影响

- 新增 1 节：1 张实测表（5 行）、3 个小结论、1 张对照表（14 行）。
- §12 数字速查不动；本节只记「实测过程与结论」，不重复速查表里的成品数字。
