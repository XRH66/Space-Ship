# 派活单：B1 `FWD_wedge` 舰首主楔形与中段上肩甲板 — v2（修复退化面 + L2.5 第一遍细节深化）

> 批次：B1　模块：`modules/mod_B1_fwd_wedge.py`（在 v1 基础上修清退化面并增量深化，v1 快照已存 `modules/versions/fwd_wedge_v1.py`）
> 目标：保持 v1 全部 7 个主体对象的大形与避让红线不变，彻底清零 v1 遗留的 86 个 BEVEL 退化面，并新增 3 个 L2.5 结构细节对象。

## 1. 修复 v1 退化面（必须归零）+ 冻结大形

- **退化面根因修复**：v1 的 `FWD_bow_wedge_01` / `FWD_shoulder_*` 在多刀斜平面切交点处产生了极短边，挂 `BEVEL` 后产生 86 个退化面。
  - 修复方法：每次 `kit.chamfer_plane` 与 `kit.cut` 之后，对网格执行一次 `bmesh.ops.dissolve_degenerate(bm, dist=2e-3, edges=list(bm.edges))` 并 `bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-3)` + 重算法线；同时对斜切壳体的 `BEVEL` 设 `segments=2, angle_deg=45.0`（或将引发退化的局部倒角降为 `BT["tiny"]`），确保最终求值 `degenerate == 0`、`nonmanifold == 0`。
- **大形与避让红线严格不变**：原有 7 个对象名称、位置与避让红线（`SPD_keel` 区 `max_z <= 4.55`、`MID_08` 内舱区 `max_x <= 6.95`）保持不动。
- **只写** `modules/mod_B1_fwd_wedge.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或其他模块；不要调 `tools/gui_open.py`）。只建 `+X` 右舷（`min_x >= 0.0`，无 `MIRROR`）。

## 2. 本轮 L2.5 第一遍细节增量（新增 3 个对象，参数读 `spec.FWD_WEDGE_L25`）

记 `F = spec.FWD_WEDGE`，`L25 = spec.FWD_WEDGE_L25`。

1. **`FWD_deck_panels_01`**（顶甲板 4 处 45° 切角次级装甲盖板 + 嵌入式拉手槽与亮钢边框，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 读 `L25["deck_hatches"]` 的 4 块：
     - 前两块（位于 `FWD_shoulder_front_01` 与 `FWD_shoulder_aft_01` 水平顶面）：直接用 `kit.chamfer_rect` + `kit.prism_z` 建嵌入母面 10 mm 的 45° 切角盖板（`kit.OR`），每块顶面加一条亮钢压框（`kit.LG`）与深黑拉手槽（`kit.BK`）。
     - 后两块（位于 `FWD_deck_mid_01` 倾斜上肩甲板，其顶面自 `(3.60, 4.76)` 斜降至 `(7.15, 4.24)`）：**按真实斜面倾角贴合**（用 `kit.raycast_frame` 贴到 `FWD_deck_mid_01` 顶面或按斜面法向构建局部 `m4` 矩阵 + `kit.local_plate_z`），确保盖板与斜面完全平行贴实、既不悬空也不半截埋入！

2. **`FWD_deck_vents_01`**（顶甲板 4 处深黑内凹散热百叶窗，对齐俯视 2B 黑色槽口，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 读 `L25["deck_vents"]` 的 4 处 `(x0, x1, y0, y1, z_top, slats)`：
     - 前两处贴在水平顶面，后两处按 `FWD_deck_mid_01` 真实斜面法向贴合；
     - 每处由 45° 切角外框（`kit.GU`）、深黑底板（`kit.BK`）与 `slats`（7）道亮钢百叶叶片（`kit.LG`）组成。

3. **`FWD_waist_struct_01`**（暴露深灰腰舱外侧 `X=4.35` 重工竖向加强肋与纵向承力桁梁，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 位置：贴在 `FWD_core_fwd_01` 垂直外侧壁 `X = 4.35`（`Y ∈ [-14.20, -4.85]`，`Z ∈ [-1.75, +2.55]`）。
   - 按 `L25["waist_rib_ys"]`（7 道）建嵌入侧壁 20 mm 的竖向 H/工字风格加强肋（宽 `0.18 m`，外伸 `0.22 m`，材质 `kit.GU`，外侧贴窄亮钢翼板 `kit.LG`）。
   - 按 `L25["waist_beam_zs"]`（3 道）建纵向水平承力桁梁（`Y ∈ [-14.20, -4.85]`，外伸 `0.14 m`，材质 `kit.GU`）与深黑凹槽背板（`kit.BK`），让舰首与 08 之间暴露的深灰机械腰舱充满重工骨架层次。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v2 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、**`degenerate == 0`**、`bad_material_slots == []`。
2. **严格 +X 与避让红线全过**：`min_x >= -0.001`、`max_x <= 7.20`，无 `MIRROR`；`SPD_keel` 区（`Y >= -10.20, X <= 3.00`）`max_z <= 4.55`；`MID_08` 内舱区（`Y >= -4.25, Z <= 4.20`）`max_x <= 6.95`。
3. **面数与修改器规范**：单侧总三角面 `<= 18,000`（10 对象），外露可见对象保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
4. **斜面贴合**：中段上肩甲板上的盖板与百叶必须顺斜面倾角贴实，不得水平悬挑。
5. **出图完整**：`renders/sample/fwd_wedge_v2_{side,top,front,oblique,close}.png` 与 `build/samples/fwd_wedge_v2.blend` 全部落盘，回报 JSON 摘要。
