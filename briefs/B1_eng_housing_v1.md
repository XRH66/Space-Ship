# 派活单：B1 `ENG_housing` 尾部对称主引擎舱总成 — v1（L1/L2 规整主体壳体）

> 批次：B1（主骨架）　模块：`modules/mod_B1_eng_housing.py`
> 目标级别：本轮**只做 L1/L2 规整主体壳体（上倾黑+橙引擎舱、外侧深灰 A1.A 主推进舱、尾部喷口收口方舱、承力挂架）**，L2.5/L3 细节（散热格栅、管线、螺栓、喷口内芯）留到 v2/v3 与 B8。

## 1. 写作用域与铁律

- 动手前先读：`spec.py`（`ENG_HOUSING` 段）、`modules/ship_kit.py`、`docs/BUILD_CONVENTIONS.md` §3–§4d。
- **只写** `modules/mod_B1_eng_housing.py`（禁止改 `spec.py`、`modules/ship_kit.py`、`.blend` 或其他模块；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷独立引擎组**（所有顶点严格 `x >= 3.55`，不碰对称面 `X=0`，镜像由 `tools/build_ship.py` 统一生成左右对称 2 组主引擎；**严禁挂 `MIRROR` 修改器**）。
- 全部坐标/尺寸从 `spec.ENG_HOUSING` 读取，复用 `modules/ship_kit.py`，斜切/前倾一律用 **恒定截面 + `kit.chamfer_plane` 平面切**（D023）。
- 避让硬红线：
  - `min_x >= 3.54`（严格避让 `SPD_keel` 外侧颊 `X <= 3.45`）
  - `min_y >= 10.40`（严格避让 `MID_08` 端盖后缘 `Y = +10.204`）

## 2. 本轮构建清单（仅 7 个清晰主体对象）

记 `E = spec.ENG_HOUSING`，`hs = E["seam_w"] * 0.5`（20 mm），`BT = spec.BEVEL_TIERS`。外露主体全部在布尔/平面切完成后统一挂未塌陷 `BEVEL`（`BT["small"]` = `0.020` 或 `BT["medium"]` = `0.035`）+ `WEIGHTED_NORMAL`。

1. **`ENG_upper_fwd_01`**（上倾深灰引擎进气前舱，材质 `kit.GU`，挂 `BT["small"]` 倒角）
   - 先用 `kit.extrude_y` 以 `E["up_sec_xz"]` 拉伸 `Y ∈ [E["up_y_front"] - 0.10, E["up_y_split"] - hs]`。
   - **前倾进气面（D023 平面切）**：过底前点 `P_bot = (4.9, E["up_y_front"] + E["up_front_tilt_dy"], E["up_z0"])` 与顶前点 `P_top = (4.9, E["up_y_front"], E["up_z1"])` 做单一斜平面（朝前下外法向 `(0.0, -(up_z1 - up_z0), -(up_front_tilt_dy)).normalized()`，确保切掉前下方多余角、保留上部前探 ~14° 的前倾特征！）。
   - **前部深凹进气口**：读 `ic = E["up_intake_cut"]`，用 `kit.box` 在 `[ic["x0"], ic["x1"]] × [E["up_y_front"] - 0.20, E["up_y_front"] + E["up_front_tilt_dy"] + ic["depth"]] × [ic["z0"], ic["z1"]]` 建 cutter 对本件做 `kit.cut` 挖出深邃进气口，并在槽底补一块 `kit.BK` 深黑内衬背板（独立 `ENG_liner_01`）。

2. **`ENG_upper_aft_01`**（后部橙色上引擎罩，材质 `kit.OR`，挂 `BT["small"]` 倒角）
   - `kit.extrude_y` 以 `E["up_sec_xz"]` 拉伸 `Y ∈ [E["up_y_split"] + hs, E["up_y_rear"]]`。
   - **顶部散热格栅凹槽预留**：读 `gb = E["up_grille_bay"]`，用 `kit.box` 在 `[gb["x0"], gb["x1"]] × [gb["y0"], gb["y1"]] × [gb["z_floor"], 7.20]` 建 cutter 做 `kit.cut` 挖出 0.40 m 深凹槽。
   - **后上 45° 收口切角**：在 `y = up_y_rear, z = up_z1` 处用 `kit.chamfer_plane` 切 `0.65 m`（切点 `(4.9, up_y_rear - 0.65, up_z1)`，法向 `(0, 0.7071, 0.7071)`）。

3. **`ENG_main_pod_01`**（外侧深灰主推进舱 A1.A 主体，材质 `kit.GU`，挂 `BT["medium"]` 倒角）
   - `kit.extrude_y` 以 `E["pod_sec_xz"]` 拉伸 `Y ∈ [E["pod_y0"], E["pod_y1"]]`。
   - **外侧中央横向散热凹带**：读 `bc = E["pod_band_cut"]`，用 `kit.box` 在 `[bc["x_in"], 9.10] × [bc["y0"], bc["y1"]] × [bc["z0"], bc["z1"]]` 建 cutter 做 `kit.cut` 挖出贯穿外侧中部的深凹槽带（深 0.40 m，匹配参考图 A1.A 引擎舱最醒目的中央横向暗带）。
   - 前端外棱做一刀 45° 迎流切角（`0.45 m`，切点 `(8.82 - 0.45, pod_y0, 0.0)`，法向 `(0.7071, -0.7071, 0.0)`）。

4. **`ENG_aft_block_01`**（尾部喷口收口方舱，材质 `kit.GU`，挂 `BT["small"]` 倒角）
   - `kit.extrude_y` 以 `E["aft_sec_xz"]` 拉伸 `Y ∈ [E["aft_y0"], E["aft_y1"]]`。
   - **尾部深凹喷口腔**：读 `nc = E["aft_nozzle_cut"]`，用 `kit.box` 在 `[nc["x0"], nc["x1"]] × [E["aft_y1"] - nc["depth"], E["aft_y1"] + 0.10] × [nc["z0"], nc["z1"]]` 建 cutter 做 `kit.cut` 挖出 1.15 m 深八角/方框喷口内腔（为 B8 装 `ENG_nozzle` / `ENG_core` 预留）。
   - 尾端后外立棱切 45° `0.35 m`。

5. **`ENG_pylon_01`**（承力挂架与结构桥接箱，材质 `kit.GU`，挂 `BT["small"]` 倒角）
   - 范围：`X ∈ [E["pylon_x0"], E["pylon_x1"]]`、`Y ∈ [E["pylon_y0"], E["pylon_y1"]]`、`Z ∈ [E["pylon_z0"], E["pylon_z1"]]`。
   - 切出前下 45° 迎流斜切（`0.90 m`）与后下 45° 收口（`0.70 m`），把 `ENG_upper_fwd/aft`、`ENG_main_pod_01` 与船体主骨架牢牢连成整体（无任何悬空件）。

6. **`ENG_seam_collar_01`**（两大主缝内衬与凹腔深黑背板，材质 `kit.BK`，不挂倒角）
   - 用同一 `kit.SB()` 收集：
     - `up_y_split` 主缝内缩 `80 mm` 挡板（防上舱前后缝透光）；
     - `pod_y1 .. aft_y0` 主缝内缩 `120 mm` 连接颈芯（防外舱与尾块之间透光）；
     - `ENG_upper_fwd_01` 进气口深黑内衬、`ENG_main_pod_01` 侧面凹带深黑背衬、`ENG_aft_block_01` 喷口腔深黑内底板。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py eng_housing_v1 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 独立侧舱与避让**：求值后 `min_x >= 3.54`、`max_x <= 8.88`、`min_y >= 10.40`、`max_y <= 22.95`，无任何 `MIRROR` 修改器。
3. **高度对齐规格**：`min_z >= -3.60`、`max_z <= 6.76`（与 `spec.ENG_HOUSING` 误差 `<= 0.05 m`）。
4. **面数与修改器规范**：单侧总三角面 `<= 15,000`，外露主体保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/eng_housing_v1_{side,top,front,oblique,close}.png` 与 `build/samples/eng_housing_v1.blend` 全部落盘，回报 JSON 摘要。
