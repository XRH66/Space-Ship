# 派活单：B1 `ENG_housing` 尾部对称主引擎舱总成 — v2（L2.5 第一遍细节深化）

> 批次：B1　模块：`modules/mod_B1_eng_housing.py`（在已验收的 v1 基础上增量深化，v1 快照已存 `modules/versions/eng_housing_v1.py`）
> 目标：冻结 v1 全部 7 个主体壳体不动，新增 5 个 L2.5 结构细节对象，补齐进气口导流叶、顶部散热格栅、A1.A 侧凹带横栅、喷口内框与上舱侧壁叠板。

## 1. 冻结清单（严禁改动，D018）

以下 v1 既有 7 个对象外形、坐标、倒角与材质**完全冻结不变**：
- `ENG_upper_fwd_01`、`ENG_upper_aft_01`、`ENG_main_pod_01`、`ENG_aft_block_01`、`ENG_pylon_01`、`ENG_seam_collar_01`、`ENG_liner_01`

铁律不变：
- **只写** `modules/mod_B1_eng_housing.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或其他模块；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（所有顶点 `x >= 3.54`，无 `MIRROR`）。
- 全部新参数从 `spec.ENG_HOUSING` 与 `spec.ENG_HOUSING_L25` 读取。

## 2. 本轮增量清单（新增 5 个 L2.5 对象）

记 `E = spec.ENG_HOUSING`，`L25 = spec.ENG_HOUSING_L25`。

1. **`ENG_intake_vanes_01`**（上进气口内部 4 道横向导流叶片 + 亮钢前缘条，挂 `BT["tiny"]` 倒角）
   - 在 `ic = E["up_intake_cut"]`（`x0..x1`, `z0..z1`）内按 `L25["intake_vane_n"]`（4）均匀排布横向叶片（厚 `0.055 m`，沿 Y 深 `0.65 m`，起点按前倾面线性插值退后 `0.15 m` 确保完全落在进气口内部绝不伸出前倾面！材质 `kit.GU`），每片前端加一条亮钢前缘（`kit.LG`）。

2. **`ENG_top_grille_01`**（橙色上罩顶部凹槽 12 道横向散热格栅 + 2 道纵向亮钢压条 + 深黑底，挂 `BT["tiny"]` 倒角）
   - 在 `gb = E["up_grille_bay"]`（`x0..x1`, `y0..y1`, `z_floor=6.32`）内：
     - 深黑底板（`kit.BK`，`z ∈ [6.31, 6.37]`）；
     - 12 道沿 X 跨槽的横向散热叶片（`kit.GU`，沿 Y 均分，厚 `0.045 m`，`z ∈ L25["top_grille_z"]` = `6.36..6.66`）；
     - 2 道沿 Y 贯通的纵向亮钢压条（`kit.LG`，中心 `x ∈ L25["top_bar_xs"]`，宽 `0.07 m`，`z ∈ [6.65, 6.70]`，低于顶面 `6.72`）。

3. **`ENG_pod_louvers_01`**（外侧 `A1.A` 主推进舱中央凹带 6 道重工水平长鳍片 + 3 道竖向加强隔肋，挂 `BT["tiny"]` 倒角）
   - 在 `bc = E["pod_band_cut"]`（`y0..y1`, `z0..z1`, `x_in=8.42`）内：
     - 6 道沿 Y 贯通的水平长鳍片（`kit.GU`，在 `z0+0.08..z1-0.08` 均分，厚 `0.048 m`，`x ∈ L25["pod_louver_x"]` = `8.46..8.79`），每片外缘略带亮钢高光边或间隔用 `kit.LG` 提亮层次；
     - 3 道竖向加强隔肋（`kit.LG`，按 `pod_rib_fracs` 0.25/0.50/0.75 定位，沿 Y 宽 `0.12 m`，`x ∈ [8.44, 8.80]`，`z ∈ [z0+0.01, z1-0.01]`）。

4. **`ENG_nozzle_frame_01`**（尾部深凹喷口腔周向加强环框 + 亮钢外唇框，挂 `BT["tiny"]` 倒角）
   - 在 `nc = E["aft_nozzle_cut"]`（`x0..x1`, `z0..z1`）内壁沿 `L25["nozzle_ring_ys"]`（22.05 / 22.45 / 22.82）建 3 道四边闭合矩形加强环框（宽 `0.09 m` 向内伸出，沿 Y 厚 `0.075 m`，前两道 `kit.GU`，最外口沿一道 `kit.LG` 亮钢唇框）。

5. **`ENG_upper_panels_01`**（上引擎舱外侧面 `X=6.25` 两块 45° 切角嵌入式次级装甲板与散热槽，挂 `BT["tiny"]` 倒角）
   - 遍历 `L25["upper_side_plates"]` 的两项（前深灰罩 + 后橙色罩外侧面）：
     - 用 `kit.chamfer_rect(y0, y1, z0, z1, ch)` + `kit.prism_x(..., 6.24, 6.295, mat)` 建嵌入侧壁 10 mm 的 45° 切角叠板；
     - 中央加一处深黑内凹散热窗（`kit.BK` 底 + 4 道横向 `kit.LG` 百叶条）。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py eng_housing_v2 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 与避让**：`min_x >= 3.54`、`max_x <= 8.88`、`min_y >= 10.40`、`max_y <= 22.95`，无 `MIRROR`。
3. **v1 冻结不变**：原有 7 个对象包围盒不变（偏差 `<= 0.005 m`）。
4. **面数可控**：单侧总三角面 `<= 16,000`（12 对象），外露可见对象保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/eng_housing_v2_{side,top,front,oblique,close}.png` 与 `build/samples/eng_housing_v2.blend` 全部落盘，回报 JSON 摘要。
