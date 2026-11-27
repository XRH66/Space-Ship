# 派活单：B1 `FWD_wedge` 舰首主楔形与中段上肩甲板 — v3（D033 反同质化 + 清零退化面 + 25° 驾驶舱前倾接口）

> 批次：B1　模块：`modules/mod_B1_fwd_wedge.py`（基于 `modules/versions/fwd_wedge_v1.py` 重构，按 D033 严禁在舰首甲板乱贴百叶窗网格）
> 目标：清零 v1 的 86 个倒角退化面；将舰首前颊按参考图切出 **25° 前倾驾驶舱接口**（承接 B2/B3 平面装甲玻璃嵌套）；用「大折面装甲分缝 + 暴露腰舱承力桁架 + 舰首拖曳/传感硬点」做出与引擎舱截然不同的硬表面语言。

## 1. 必须先修清的 2 项主体几何

1. **彻底清零退化面（`degenerate == 0`）**：每次 `kit.chamfer_plane` / `kit.cut` 后执行 `bmesh.ops.dissolve_degenerate(bm, dist=2e-3, edges=list(bm.edges))` 与 `bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-3)` + 重算法线；斜切壳体 `BEVEL` 用 `width=BT["tiny"]`（或 `BT["small"]`）、`segments=2, angle_deg=45.0`，确保求值后 `degenerate == 0`、`nonmanifold == 0`。
2. **`FWD_bow_wedge_01` 前脸 25° 前倾切角**：参考 `FWD_wedge_read.png` 2A，驾驶舱风挡上檐前探、下巴后收约 25°。在 `FWD_bow_wedge_01` 最前端（`Y = y_nose`）用一刀 `kit.chamfer_plane` 过 `(0.0, y_nose, bow_z_top0)`、法向 `(0.0, -cos(25°), -sin(25°))`（即 `(0.0, -0.9063, -0.4226)`）切出规整 25° 前倾前脸，让后续 B2/B3 的前倾 `CPK_frame` 与平面 `CPK_glass` 严丝合缝卡入！

铁律不变：
- **只写** `modules/mod_B1_fwd_wedge.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或其他模块；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（`min_x >= 0.0`，无 `MIRROR`）；严守 `SPD_keel` 避让（`Y >= -10.20, X <= 3.00` 处 `max_z <= 4.55`）与 `MID_08` 内舱避让（`Y >= -4.25, Z <= 4.20` 处 `max_x <= 6.95`）。

## 2. 反同质化 L2.5/L3 细节增量（新增 4 个差异化对象，严禁乱贴百叶窗）

1. **`FWD_armor_plates_01`**（非对称大折面橙色叠板与工艺阶台，守 75% 干净大面，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 仅建 **3 块不同造型与功能的装甲阶台**（绝不重复复制）：
     - 前宽肩（`FWD_shoulder_front_01` 顶面 `Z = 5.15`）：1 块非对称 45° 切角重工检修舱盖（`X ∈ [0.40, 2.35]`、`Y ∈ [-14.40, -11.20]`、`Z ∈ [5.14, 5.22]`，`kit.OR` + 1 条深黑铰链槽 `kit.BK` + 2 个亮钢闭锁扣 `kit.LG`）；
     - 脊柱前侧肩（`FWD_shoulder_aft_01` 顶面 `Z = 4.76`）：1 块长条梯形加厚护肩甲板（`X ∈ [3.40, 5.45]`、`Y ∈ [-9.40, -5.20]`、`Z ∈ [4.75, 4.83]`，`kit.OR`，前外角 45° 大切 `0.55 m`）；
     - 中段上肩斜甲板（`FWD_deck_mid_01` 顶面自 `(3.60, 4.76)` 斜降至 `(7.15, 4.24)`）：**按真实斜面法向贴合** 2 块不对称长度的薄装甲检修板（前块 `Y ∈ [-3.20, +1.60]`、后块 `Y ∈ [+4.20, +8.80]`，厚 `0.045 m`，`kit.OR` + `kit.LG` 窄压条），零悬空。

2. **`FWD_waist_truss_01`**（暴露深灰腰舱外侧 `X=4.35` 真实重工桁架骨架 + 纵向冷却主管，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 贴在 `FWD_core_fwd_01` 垂直外侧壁 `X = 4.35`（`Y ∈ [-14.20, -4.85]`，`Z ∈ [-1.75, +2.55]`）：
     - 7 道竖向工字型承力肋（`L25["waist_rib_ys"]`，`kit.GU` + 亮钢翼缘 `kit.LG`）；
     - 上下 2 道纵向主桁梁（`Z = -1.25` 与 `Z = +2.15`，`kit.GU`）+ 中间 3 组 **45° 斜交承力斜撑杆**（打破横平竖直网格感，形成真实工业桁架结构！）；
     - 1 根粗大纵向主冷却硬管（`kit.cyl_y`，`X = 4.48, Z = 0.40, r = 0.14 m`, `Y ∈ [-14.0, -4.9]`, `kit.GU` + 4 个亮钢法兰环 `kit.LG`）。

3. **`FWD_bow_hardware_01`**（舰首专属功能件：拖曳硬点耳座、前部航行灯座、仅 1 对参考图明确存在的细长槽口，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 舰首前楔外侧斜颊（`Y ∈ [-19.8, -16.8]`，`Z ∈ [1.85, 2.35]`）：贴合外侧 15.7° 收分斜面装 1 组重工牵引/系留耳座（`kit.GU` 底座 + `kit.LG` 粗销轴 `kit.cyl_y`）与 1 颗嵌装航行红灯（`kit.RL`，对齐侧视 2A 驾驶舱后下方小红灯！）。
   - 顶甲板仅在俯视 2B 明确可见的 `x140..158`（`Y ∈ [-18.8, -17.8]`, `X ∈ [1.85, 2.45]`）处做 1 处紧凑 4 槽小型散热孔（深黑底 + 4 道细槽，不再到处铺大百叶窗！）。

4. **`FWD_bolts_01`**（克制的接缝与盖板角部六角螺栓，材质 `kit.LG`，**不挂 BEVEL**）
   - 仅沿前宽肩盖板四角、护肩甲板边缘与腰舱主肋端头布置约 40–60 颗真实六角螺栓（`af = 0.048 m, rise = 0.015 m`）。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v3 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、**`degenerate == 0`**、`bad_material_slots == []`。
2. **严格 +X 与避让红线全过**：`min_x >= -0.001`、`max_x <= 7.20`，无 `MIRROR`；`SPD_keel` 区（`Y >= -10.20, X <= 3.00`）`max_z <= 4.55`；`MID_08` 内舱区（`Y >= -4.25, Z <= 4.20`）`max_x <= 6.95`。
3. **25° 前倾接口到位**：`FWD_bow_wedge_01` 前脸呈规整 ~25° 上前探、下后收斜面，为 B2/B3 驾驶舱嵌套做好接口。
4. **面数可控**：单侧总三角面 `<= 24,000`（11 对象），外露可见对象保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/fwd_wedge_v3_{side,top,front,oblique,close}.png` 与 `build/samples/fwd_wedge_v3.blend` 全部落盘，回报 JSON 摘要。
