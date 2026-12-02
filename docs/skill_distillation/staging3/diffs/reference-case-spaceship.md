# diff：`references/case-spaceship.md`（S2-C，§11c 续写）

> 本篇是案例篇，允许项目名词、坐标与路径。定位按锚点原文，不写行号。

---

## Hunk 1：§11c 对照表续行

**锚点**：§11c 对照表最后一行（`tools/review_corner_check.py` 的 `rdp` / `yv_side` / `yv_top`）之后

```markdown
| `tools/export_detail_anchors.py` | `collect_polys`、`draw_guide` | `scripts/anchor_export.py`：`Projection`、`collect_polys`、`draw_guide` |
| `tools/gen_tex_top_fwd.py`、`gen_tex_top_spd.py`、`gen_tex_side_eng.py`、`gen_tex_side_cargo.py`、`gen_tex_side_fwd_pod.py` | 投影、`poly_sdf` / `seg_distance` / `obox_d`、`groove/slot/louver/rivet/pad_up`、模糊/曲率、通道写图 | `scripts/detail_tex.py`：`Projector`、`polygon_sdf`、`segment_distance`、`oriented_box_sdf`、`relief_*`、`gaussian_soft`、`binomial_blur5`、`curvature_from_height`、`two_scale_difference`、`Channel`、`compose_rgb` |
| `tools/gen_tex_top_fwd.py`、`gen_tex_side_eng.py`、`gen_tex_side_cargo.py`、`gen_tex_top_spd.py`、`gen_tex_side_fwd_pod.py` | 描边文字/chevron/警示条/条码/单侧 Logo、预览 | `scripts/detail_decal.py`：`tracked_text`、`fitted_text`、`chevron`、`hazard_strip`、`hazard_indexed`、`barcode_block`、`logo_layer`、`preview_composite` |
| `tools/gen_tex_hull_emissive.py` | `_save_emissive` core+halo | `scripts/detail_decal.py`：`pack_emissive` |
| `tools/rig_ship.py` | `_split_mesh_by_islands`、`_parent_keep_world`、镜像零点、对称实测、`_lock_materials_to_object_space`、`_route_object` | `scripts/rigkit.py`：`split_mesh_by_islands`、`parent_keep_world`、`setup_mirror_origin`、`bind_mirror`、`symmetry_error`、`lock_materials_to_object_space`、`route_by`（`PIVOT_SPECS` 留在本篇） |
| `tools/rig_ship.py` | 枢轴证据 / 行程干涉（原版没有；SK1 冷读新增） | `scripts/rigcheck.py`：`pivot_report`、`sweep_interference` |
| `tools/portflip_lib.py` | `_components`、`gate_box/rect/image`、`resolve_centers`、`apply_flips`、`verify_port_texture` | `scripts/decalsafe.py`：`components`、`gate_*`、`resolve_centers`、`apply_flips`、`verify_texture`、`flip_image` |
| `tools/portflip_lib.py` | `bake_port_readable` | `scripts/decalbake.py`：`bake_mirror_rotation`（项目断言变 `expected=`） |
| `tools/measure_assemblies.py` | `render_model_masks` | `scripts/maskrender.py`：`setup_workbench`、`render_views`、`feature_points` |
```

---

## Hunk 2：把「延后到 S2-C」改为已落地

**锚点**：§11c 表末段以 `**延后到 S2-C**：` 开头的那一行

```markdown
**S2-C 已落地**：`anchor_export.py`、`detail_tex.py` + `detail_decal.py`、`rigkit.py`、`decalsafe.py` + `decalbake.py`、`maskrender.py`。未收的区域美术、项目调色板与常量见 `staging3/REMOVED.md`，项目值见下节。
```

---

## Hunk 3：新增 `### 11c-1 S2-C 项目专有数据`

**锚点**：`## 12. 数字速查` 之前

```markdown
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

```

---

## 影响

- 对照表 +9 行；替换 1 行「延后」；新增 1 个小节（枢轴表 15 行、画布表 5 行、调色板 6 行、审美规则 4 行）。§12 数字速查不动。