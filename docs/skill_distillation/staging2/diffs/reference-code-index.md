# diff：`references/code-index.md`（改篇，4 处）

> 目标：正式版 `code-index.md`（86 行）。登记 S2 新增的 9 个脚本、两个被改的现有脚本，并补上 gate 三个审计键的产出命令（冷读报告查出的断链）。
> 定位按锚点原文。

---

## Hunk 1：方法层表格补两行（`camkit.py` 行之后）

**锚点**：`| `camkit.py` | 针孔相机、沿视线对位、最低可见边残差 |` 这一行之后

```markdown
| `refcalib.py` | 正交参考图的像素↔世界标定：每屏轴一条带符号的仿射通道；对称轴用镜像 IoU 扫描定 | `Channel`、`View`（`world / pixel / box_world`）、`fold_interval`、`merge_span`、`mirror_axis` | `fitting.md` §2a、§2e | `--selftest` | [自检 + 对拍] |
| `scanstruct.py` | 结构实测的三个算子：颜色规则掩膜、逐列边界 / 游程投票 / 一维峰值、RDP 保角顶点与钳位命中率 | `luminance`、`mask_band / mask_above / mask_below / mask_diff / mask_absdiff`、`combine`、`strip_rows`、`label_components`、`keep_components`、`column_edges`、`edge_vote`、`peaks_1d`、`rdp_keep`、`clamp_hit_rate` | `fitting.md` §2d、§2e | `--selftest` | [自检 + 对拍] |
```

---

## Hunk 2：几何原语层表格之后新增「S2 新增」子表

**锚点**：`### 原语的跨领域用例` 之前

```markdown
### 几何原语层（S2 新增，从实战项目抽出，均带 `--selftest` 与项目原版对拍）

纯核心不 import bpy；标 bpy 的是适配层。对拍报告与判据见抽取工作记录。

| 脚本 | 依赖 | 做什么 | 关键函数 | 原理 | 状态 |
|---|---|---|---|---|---|
| `poly2d.py` | 纯 | 二维闭环：耳切（原样 + 修正版）、45° 切角、半平面 / 带裁剪 | `area2`、`dedupe_poly`、`chamfer_rect`、`point_in_polygon`、`ear_clip`、`ear_clip_exact`、`clip_half_2d`、`clip_z`。**新代码用 `ear_clip_exact`**；`ear_clip` 为对拍保留原行为，它在「反折顶点恰好落在候选耳边上」时会重复覆盖 | `geometry-math.md` §2b、§4 | [自检 + 对拍] |
| `polyline.py` | 纯 | 开放折线：点线距、斜接偏移、按坐标带逐段裁剪（不越界外推） | `seg_dist`、`offset_path`、`clip_path_z` | `geometry-math.md` §2b | [自检 + 对拍] |
| `meshbuild.py` | 纯 | 焊接收集器与盒体：顶点池按位置焊接、面带槽键、4×4 帧 | `Collector`、`m4_apply`、`box`、`box_local` | `geometry-math.md` §2b、§3 | [自检 + 对拍] |
| `prims.py` | 纯 | 实体原语：棱柱、带孔板、回转（开放 / 闭合剖面）、环板 | `prism_x/y/z`、`prism`、`plate_holes`、`lathe_open`、`revolve_closed`、`ring_plate` | `geometry-math.md` §2b、§3 | [自检 + 对拍] |
| `sectionkit.py` | 纯 | 恒定截面对象：facet 命名、面上参数化取点、带、路径、切向、面上标架 | `ConstantSection`（`at / param / band / path_of / tangent / offset / place_on`、`winding_ok`） | `geometry-math.md` §2b、§7 | [自检 + 对拍] |
| `detailgen.py` | 纯 | 带用途标签的小件生成器：六角头、圆帽、螺栓环、环形贴花、百叶、沉槽、铭牌 | `PURPOSES`、`check_purpose`、`hex_head`、`hex_frustum`、`round_cap`、`ring_bolt`、`ring_decal`、`louver`、`slot`、`label`、`label_framed` | `geometry-math.md` §7、§8 | [自检 + 对拍] |
| `build_bpy.py` | bpy | 收集器落地为对象：材质槽重排、补洞、倒角 + 加权法线；带孔板的 tessellator 适配 | `finish`、`add_bevel`、`extrude`、`surface_patch`、`matrix_from`、`mathutils_triangulator` | `geometry-math.md` §3、§5 | [自检 + 对拍] |
| `boolops.py` | bpy | 布尔与半空间平面切；剪影棱柱裁切 | `clean`、`union`、`cut`、`intersect`、`chamfer_plane`、`polytope_from_planes`、`clip_to_silhouette` | `geometry-math.md` §2b、§6b | [自检 + 对拍] |
| `meshquery.py` | bpy | BVH 查询：射线贴面标架、对象间干涉三角对 | `build_bvh`、`overlap_pairs`、`raycast_frame` | `geometry-math.md` §6b、§7 | [自检 + 对拍] |

```

---

## Hunk 3：现有两行改写（新增函数）

**锚点**：`| `eval_audit.py` (bpy) | 求值后审计：非流形、退化、自交、法线 |` 行，与 `| `silhouette_iou.py` |` 行

```markdown
| `eval_audit.py` (bpy) | 求值后审计：非流形、退化、自交、法线；**按对象列表审计 + 材质槽失效 + 合并 bbox** | `audit_object`、`audit_objects(objs)`；`-- COL_X --out a.json`；`--make-copies / --clear-copies`；`-- --selftest` | `geometry-math.md` §9 | `--selftest` | [已验证] |
| `silhouette_iou.py` | 同机位剪影 IoU、多出面积、最差列 / 行、叠图；**四极 / 最宽列、最大暗块、特征点比对** | `compare`、`extremes`、`largest_component`、`dark_blob`、`g2_compare`；CLI 同前；`--selftest` | `fitting.md` §2e、§4 | `--selftest` | [已验证] |
```

---

## Hunk 4：补「审计键 → 产出命令」表（gate 的断链）

**锚点**：`## 项目里的参考写法（不在 skill 里，按原理现写时可参照）` 之前

```markdown
### 闸门要的三个审计键，各自由谁产出

`gate.py` 的 `check_accept` 要求 `accept.json` 的 `audits` 里三个键都是字符串 `"pass"`；三个键的来源此前没有写明，这里补齐。

| `audits` 键 | 谁来产出 | 写进 `accept.json` 的值 |
|---|---|---|
| `eval_audit` | `blender -b x.blend --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
| `audit_objects` | 在 Blender 会话里 `r = eval_audit.audit_objects([...])`，读 `r["verdict"]` | `r["verdict"]`（`"pass" / "fail"`） |
| `audit_instances` | `blender -b x.blend --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |

报告本体（对象数、各项计数、`bad_slots`、bbox）不塞进 `accept.json`，进工作记录；`accept.json` 那三个位置只放状态字符串。

```

---

## 影响

- 方法层 +2 行、几何原语层 +1 子表（7 行）、现有 2 行改写、新增 1 个小节（4 行）。
- 「还没抽的原语」一节可补一条「贴图 SDF 与装配绑定延后」，由主控决定是否并入。
