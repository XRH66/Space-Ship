# 派活单：B1 `SPD_keel` 中轴脊柱主龙骨 — v1（L1/L2 主体恒定截面与规整外廓）

> 批次：B1（首件主骨架）　模块：`modules/mod_B1_spd_keel.py`
> 目标级别：本轮**只做 L1/L2 规整主体壳体、爬坡平面切、主结构分缝与两大凹槽仓位**（不加螺栓/管线/散热片/圆环细节，那些留到 v2 与 B10）
> 规范依据：`docs/BUILD_CONVENTIONS.md`（尤其是 §1、§3、§4b、§4c、§4d）、`spec.py`（`SPD_KEEL`）、`modules/ship_kit.py`

## 1. 写作用域与铁律

- 动手前先读：`spec.py`（`SPD_KEEL` 段）、`modules/ship_kit.py`、`docs/BUILD_CONVENTIONS.md` §3–§4d。
- **只写** `modules/mod_B1_spd_keel.py`（禁止改 `spec.py`、`modules/ship_kit.py`、`.blend` 或其他 `mod_*`；不要调 `tools/gui_open.py`，送显由主控做）。
- 只建 **+X 右舷**（所有顶点满足 `x >= 0.0`，对称面 `X = 0` 处封闭成独立流形体，镜像由 `tools/build_ship.py` 统一完成；模块内严禁加 `MIRROR` 修改器）。
- 全部坐标、尺寸、截面点直接从 `spec.SPD_KEEL` 读取，**禁止手写魔数覆盖规格**。
- 复用 `from modules import ship_kit as kit`（`kit.SB`、`kit.extrude_y`、`kit.finish`、`kit.cut`、`kit.chamfer_plane`、`kit.add_bevel`、`kit.audit_objects`），不重抄基础网格工具。
- 沿 Y 变化的爬坡段与切角一律采用 **恒定截面 + `kit.chamfer_plane` 平面切**（D023），禁止逐站缩放 loft。
- 工业规整化原则（老大要求）：横平竖直 + 规整 45°/16° 折面，不跟随参考图低分辨率像素噪点做歪斜边。

## 2. 本轮构建清单（仅 9 个结构对象，职责清晰）

全部对象归入 `ctx["collection"]`，以 `kit.GU`（`M_Gunmetal`）为主体材质、内部通长结构芯与凹槽背衬用 `kit.BK`（`M_Black`），可见外露主体挂 `BEVEL`（宽度 `spec.BEVEL_TIERS["small"]` = `0.020` 或 `"medium"` = `0.035`，段数 `spec.BEVEL_SEGMENTS`）+ `WEIGHTED_NORMAL`，修改器**不塌陷**。每个构建块前写一行注释 `# 功能 | 位置依据 | 装配方式`。

记 `K = spec.SPD_KEEL`，主缝半宽 `hs = K["seam_w"] * 0.5`（15 mm）：

1. **`SPD_core_01`**（内部通长承力龙骨芯，材质 `kit.BK`）
   - 范围：`Y ∈ [K["core_y0"], K["y_tail_rear"] - 0.15]`，`X ∈ [0.0, K["core_x"]]`（2.15 m），底 `Z = K["core_z0"]`（4.58 m）。
   - 顶面分三段台阶（用 `kit.union_objects` 合并为一个流形体，或在 `kit.SB` 中分段闭合建块）：前段（`core_y0` 到 `y_seam_2`）顶 `Z = K["core_z_fwd"]`（5.22 m，低于圆井底 5.30 m）；中后段（`y_seam_2` 到 `y_main_rear - 0.20`）顶 `Z = K["core_z_aft"]`（5.52 m，低于散热槽底 5.60 m 与尾管槽底 5.95 m）；尾段（`y_main_rear - 0.20` 到 `y_tail_rear - 0.15`）`X ∈ [0.0, 1.35]`、`Z ∈ [4.58, 5.52]`。
   - 作用：垫在 4 条 30 mm 主结构缝下方防止透空，且严格处于所有外壳与凹槽底内部不冒出。

2. **`SPD_cradle_01` 与 `SPD_cradle_rim_01`**（前部圆环舱座平台 + 独立半圆低矮护圈，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - 底座 `SPD_cradle_01`：范围 `Y ∈ [K["y_front"], K["y_seam_1"] - hs]`。用 `kit.extrude_y` 以 `K["sec_fwd_xz"]` 拉伸；对前外角用 `kit.chamfer_plane(ob, (3.10 - 0.85, K["y_front"], 5.0), (0.7071, -0.7071, 0.0))` 切出规整 45° 前肩；再用半径 `K["ring_r_well"]`（2.12 m）、中心 `(0.0, K["y_ring_c"])`、`Z ∈ [K["z_cradle_well"], 6.20]` 的圆柱 cutter 对底座做 `kit.cut` 挖出深井（底 `Z = 5.30 m`），切完后调用 `kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))` 保证 `X=0` 精确封闭平齐。
   - 护圈 `SPD_cradle_rim_01`（**独立流形对象，不与底座做曲面布尔**，避免碎三角）：圆心 `(0.0, K["y_ring_c"])`，`θ ∈ [0, π]`（对应 `+X = r·sinθ >= 0`, `Y = y_ring_c + r·cosθ`）按 `K["ring_segs"]`（24）段生成闭合截面环：外半径 `K["ring_r_out"]`（2.48 m）、内半径 `K["ring_r_well"]`（2.12 m），底 `Z = K["z_fwd_deck"] - 0.05`（5.40 m，嵌入底座 5 cm 零悬空）、顶 `Z = K["z_cradle_rim"]`（5.95 m），顶外棱与顶内棱各做 45° `0.06 m` 倒棱，两端 `θ = 0` 与 `θ = π`（位于 `X = 0`）封口成独立流形体。

3. **`SPD_deck_fwd_01`**（前脊柱平台段，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - `kit.extrude_y` 用 `K["sec_fwd_xz"]`，范围 `Y ∈ [K["y_seam_1"] + hs, K["y_seam_2"] - hs]`。
   - 保持 `sec_fwd_xz` 规整双护栏 + 浅槽 + 45° 外肩 + 嵌入式裙底截面，两端平齐。

4. **`SPD_deck_ramp_01`**（爬坡过渡段 + 散热仓前段，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - **必须严格按 D023 恒定截面 + 平面切生成**：
     - 先用 `kit.extrude_y` 以高位截面 `K["sec_aft_xz"]` 拉伸 `Y ∈ [K["y_seam_2"] + hs, K["y_seam_3"] - hs]`。
     - 爬坡上斜面：过点 `P0 = (0.0, K["y_seam_2"], K["z_fwd_top"])` 与 `P1 = (0.0, K["y_ramp_top"], K["z_crest"])` 做单一斜平面，方向向量 `dy = P1[1] - P0[1]`, `dz = P1[2] - P0[2]`，朝上外法向 `no = (0.0, -dz, dy).normalized()`，调用 `kit.chamfer_plane(ob, P0, no)` 一次切出规整 16.0° 工业斜坡！
     - 散热凹槽仓位（`K["bay_rad"]`）：用 `kit.box` 建 `x ∈ [-0.02, bay_rad["x_half"]]`、`y ∈ [bay_rad["y0"], bay_rad["y1"]]`、`z ∈ [bay_rad["z_floor"], 7.20]` 的 cutter 对本段做 `kit.cut` 开出干净散热仓位，并确保 `x >= 0.0`（可用 `kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))` 保证 `X=0` 精确平齐无负 X 顶点）。

5. **`SPD_deck_mid_01`**（中后高位主脊段，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - `kit.extrude_y` 用 `K["sec_aft_xz"]`，范围 `Y ∈ [K["y_seam_3"] + hs, K["y_seam_4"] - hs]`。
   - 在中央凹槽（`X ∈ [0.0, 1.50]`）上做 2 道横向浅加强肋或沉台分格（高/深 `0.06 m`，与主壳 `union_objects` 或独立 `SPD_ribs_01` 紧贴），避免 `4.8 m` 长顶面过于单调，同时严守 70/20/10 留白。

6. **`SPD_deck_aft_01`**（尾管束仓主脊段，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - `kit.extrude_y` 用 `K["sec_aft_xz"]`，范围 `Y ∈ [K["y_seam_4"] + hs, K["y_main_rear"]]`。
   - 尾部管束凹槽仓位（`K["bay_conduit"]`）：用 `x ∈ [-0.02, bay_conduit["x_half"]]`、`y ∈ [bay_conduit["y0"], bay_conduit["y1"]]`、`z ∈ [bay_conduit["z_floor"], 7.20]` 的 cutter `kit.cut` 挖出规整凹槽，再清齐 `X >= 0.0`。
   - 后端顶棱（`y = y_main_rear, z = z_crest`）用 `kit.chamfer_plane` 做一刀 45° 后上切角（宽 `0.24 m`，切点 `(0.0, K["y_main_rear"] - 0.24, K["z_crest"])`，法向 `(0.0, 0.7071, 0.7071)`，保证与 `bay_conduit["y1"]` 留足 `0.09 m` 实体顶壁）。

7. **`SPD_cheek_01` 与 `SPD_cheek_02`**（前后外扩阶梯侧颊，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - 参数分别读 `K["cheek_fwd"]` 与 `K["cheek_aft"]`。
   - 用 `kit.box` 在 `[x0, x1] × [y0, y1] × [z0, z1]` 建块后，用 `kit.chamfer_plane` 对前后外立棱各切 45° 斜角（切距 `ch`）以及顶外棱切 45° 斜角（`0.16 m`），与主脊侧壁搭接 `0.06 m`（`x0 = 3.04 < 3.10`）防止悬空缝。

8. **`SPD_tail_01`**（尾部降阶机匣收口块，材质 `kit.GU`，倒角 `BEVEL_TIERS["small"]`）
   - `kit.extrude_y` 用 `K["sec_tail_xz"]`，范围 `Y ∈ [K["y_main_rear"] - 0.05, K["y_tail_rear"]]`（前端略搭接 5 cm 进主脊后壁）。
   - 尾端后上棱用 `kit.chamfer_plane` 做 45° 切角 `0.35 m`，尾端两侧后立棱做 45° 切角 `0.25 m`。

## 3. 自检与验收硬指标（仅 5 条，全部须通过）

写完后运行无头构建与出图命令：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B1_spd_keel.py spd_keel_v1 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 半侧**：所有对象求值后顶点满足 `min_x >= -0.001`、`max_x <= 3.50`，且无任何 `MIRROR` 修改器。
3. **三视包围盒对齐 `spec.SPD_KEEL`**：总包围盒 `Y ∈ [-10.25, +20.40]`、`Z ∈ [4.50, 6.80]`、`X ∈ [0.0, 3.48]`，与规格误差 `<= 0.05 m`。
4. **面数与修改器规范**：总三角面 `<= 15,000`（单侧 L1/L2 阶段保持精炼），主体对象均保留未塌陷的 `BEVEL` + `WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/spd_keel_v1_{side,top,front,oblique,close}.png` 与 `build/samples/spd_keel_v1.blend` 全部成功落盘，回报 JSON 摘要。

## 4. 明确不要做（防偏题）

- 不要做顶部圆环雷达/舱盖细节（`SPD_ring`/`SPD_dome` 属 B10）
- 不要做散热百叶叶片、纵向管束、卡箍、螺栓阵列（留到 v2 / B10）
- 不要做两侧橙色上甲板（留到 `FWD_wedge` / 中段上壳）
- 不要修改任何 `spec.py`、`modules/ship_kit.py` 或 `tools/` 文件
