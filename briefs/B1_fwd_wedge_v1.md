# 派活单：B1 `FWD_wedge` 舰首主楔形与中段上肩甲板 — v1（L1/L2 规整主体壳体）

> 批次：B1（主骨架）　模块：`modules/mod_B1_fwd_wedge.py`
> 目标级别：本轮**只做 L1/L2 规整主体壳体、恒定截面+平面切楔形收分、驾驶舱凹腔预留与主承力深灰内芯**（L2.5/L3 细节留到 v2/v3 增量深化）。

## 1. 写作用域与铁律

- 动手前先读：`spec.py`（`FWD_WEDGE` 段）、`modules/ship_kit.py`、`docs/BUILD_CONVENTIONS.md` §3–§4d。
- **只写** `modules/mod_B1_fwd_wedge.py`（禁止改 `spec.py`、`modules/ship_kit.py`、`.blend` 或其他模块；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（所有求值顶点 `x >= 0.0`，对称面 `X=0` 封闭成独立流形体，**严禁挂 `MIRROR` 修改器**）。
- 全部坐标/尺寸直接从 `spec.FWD_WEDGE` 读取，沿 Y 变化的楔形收分与斜顶一律用 **恒定截面 + `kit.chamfer_plane` 平面切**（D023），禁止逐站缩放 loft。
- 避让硬红线：
  - `SPD_keel` 位于 `Y ∈ [-10.204, +20.353]`、`X ∈ [0.0, 3.10]`、`Z >= 4.55` → 在 `Y >= -10.20` 且 `X <= 3.05` 区域顶高不得高于 `4.55 m`（`deck_mid_xz` 从 `X = 3.02` 起步向外延伸，绝不穿插进脊柱）。
  - `MID_08` 位于 `Y ∈ [-4.246, +10.204]`、`X >= 7.10`、`Z ∈ [-3.37, +4.23]` → 中段承力内芯严格 `X <= 6.90`，上肩过渡甲板外缘 `X <= 7.15, Z >= 4.24`，与 08 内舱零穿插。

## 2. 本轮构建清单（仅 7 个清晰主体对象）

记 `F = spec.FWD_WEDGE`，`hs = F["seam_w"] * 0.5`（15 mm），`BT = spec.BEVEL_TIERS`。可见外露主体在全部布尔/平面切完成后统一挂未塌陷的 `BEVEL`（`BT["small"]` = `0.020` 或 `BT["medium"]` = `0.035`）+ `WEIGHTED_NORMAL`；内部结构芯不挂倒角。

1. **`FWD_core_fwd_01`**（前段承力深灰舰体芯，材质 `kit.GU`，不挂倒角）
   - `kit.extrude_y` 用 `F["core_fwd_xz"]`，范围 `Y ∈ [F["y_cpk_back"] + 0.10, F["y_mid_front"] - 0.05]`。
   - 前部（`y_cpk_back + 0.10 .. y_fwd_mid`）外侧按 15.7° 与舰首楔形收窄一致切一刀 `kit.chamfer_plane`（过 `(2.60, y_nose, 0)` 到 `(4.35, y_fwd_mid, 0)` 的垂直平面），保证深灰内芯绝不冒出橙色前楔外侧。

2. **`FWD_core_mid_01`**（中段承力深灰舰体芯，材质 `kit.GU`，不挂倒角）
   - `kit.extrude_y` 用 `F["core_mid_xz"]`，范围 `Y ∈ [F["y_mid_front"] - 0.10, F["y_mid_rear"] - 0.10]`。
   - 前端（`y_mid_front - 0.10`）与 `FWD_core_fwd_01` 搭接 5 cm，保证中前段与中段承力骨架连续。

3. **`FWD_bow_wedge_01`**（Zone 1 舰首前楔形橙色主壳，材质 `kit.OR`，挂 `BT["small"]` 倒角）
   - 范围：`Y ∈ [F["y_nose"], F["y_fwd_mid"] - hs]`。
   - 恒定基础截面：矩形加 45° 外下切角 `[(0.0, 5.10), (4.55, 5.10), (4.55, 1.55), (4.00, 1.00), (0.0, 1.00)]` 沿 Y 拉伸。
   - 用 3 刀 `kit.chamfer_plane` 切出规整工业楔形（全部严格平面）：
     - 顶斜面：过 `(0.0, y_nose, bow_z_top0)` 与 `(0.0, y_fwd_mid, bow_z_top1)`，朝上法向 `(0, -(z1-z0), y1-y0).normalized()`。
     - 外侧梯形收分面：过 `(bow_x0, y_nose, 3.0)` 与 `(bow_x1, y_fwd_mid, 3.0)`，朝外前法向 `(y1-y0, -(x1-x0), 0).normalized()`。
     - 上外肩 45° 切棱：在顶外沿做一道规整 45° 斜肩（切距 `0.45 m`），避免棱角成砖。
   - 驾驶舱窗凹腔预留：读 `c = F["cpk_cut"]`，用 `kit.box` 在 `[-0.02, c["x_half"]] × [c["y0"], c["y1"]] × [c["z0"], c["z1"]]` 建 cutter 做 `kit.cut` 挖出驾驶舱玻璃窗口凹腔，再 `kit.chamfer_plane(ob, (0,0,0), (-1,0,0))` 切平 `X=0` 对称面。

4. **`FWD_shoulder_front_01`**（Zone 2A 中前宽肩上甲板前段，材质 `kit.OR`，挂 `BT["small"]` 倒角）
   - 范围：`Y ∈ [F["y_fwd_mid"] + hs, F["y_spd_front"] - hs]`（在 `SPD_keel` 前端之前，跨全宽 `X = 0..6.20`）。
   - 恒定截面：`[(0.0, 5.15), (5.55, 5.15), (6.20, 4.50), (6.20, 3.05), (5.80, 2.65), (0.0, 2.65)]` 沿 Y 拉伸。
   - 侧视梯形收分：用 `kit.chamfer_plane` 过 `(4.55, y_fwd_mid, 4.0)` 与 `(6.20, y_spd_front, 4.0)` 切出规整外扩斜边，与 `FWD_bow_wedge_01` 外缘在缝处平顺衔接。

5. **`FWD_shoulder_aft_01`**（Zone 2B 脊柱两侧前肩上甲板，材质 `kit.OR`，挂 `BT["small"]` 倒角）
   - 范围：`Y ∈ [F["y_spd_front"] + hs, F["y_mid_front"] - hs]`（此段中间有 `SPD_keel`，故只建 `X >= 3.02` 外侧肩甲，绝不侵入 `X < 3.02` 脊柱区！）。
   - 恒定截面：`[(3.02, 4.76), (5.85, 4.76), (6.65, 3.96), (6.65, 3.05), (6.25, 2.65), (3.02, 2.65)]` 沿 Y 拉伸，外侧过 `(6.20, y_spd_front, 3.5)` 与 `(6.65, y_mid_front, 3.5)` 做一刀 `kit.chamfer_plane` 平顺过渡到 `6.65 m`。

6. **`FWD_deck_mid_01`**（Zone 3 中段上肩过渡甲板，材质 `kit.OR`，挂 `BT["small"]` 倒角）
   - 范围：`Y ∈ [F["y_mid_front"] + hs, F["y_mid_rear"]]`（沿 Y 跨过整个 08 区间，连接 `SPD_keel` 与 `MID_08` 顶部）。
   - 直接用 `kit.extrude_y` 以 `F["deck_mid_xz"]` 拉伸；在 `Y = y_mid_front + 0.5*(y_mid_rear - y_mid_front)` 处切一条 `30 mm` 横向结构分缝（拆为前后两段 `FWD_deck_mid_01` / `FWD_deck_mid_02` 或保留单对象双壳），前端外角切 45° `0.35 m` 过渡到 `FWD_shoulder_aft_01`。

7. **`FWD_seam_baffle_01`**（舰首三大主缝内侧深黑隔框挡板，材质 `kit.BK`，不挂倒角）
   - 在 `y_fwd_mid`、`y_spd_front`、`y_mid_front` 三条 30 mm 主缝内侧各加一道内缩 `60 mm`、沿 Y 厚 `80 mm` 的深黑挡板，彻底防止任何角度透光。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v1 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 半侧**：求值后 `min_x >= -0.001`、`max_x <= 7.20`，无任何 `MIRROR` 修改器。
3. **避让红线全过**：所有对象在 `Y >= -10.20` 且 `X <= 3.00` 区域 `max_z <= 4.55`（零穿插 `SPD_keel`）；在 `Y >= -4.25` 且 `Z <= 4.20` 区域 `max_x <= 6.95`（零穿插 `MID_08` 内舱）。
4. **面数与修改器规范**：单侧总三角面 `<= 15,000`，外露橙色主体均保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/fwd_wedge_v1_{side,top,front,oblique,close}.png` 与 `build/samples/fwd_wedge_v1.blend` 全部落盘，回报 JSON 摘要。
