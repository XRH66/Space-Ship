# 派活单：B1 `SPD_keel` 中轴脊柱主龙骨 — v3（L3 重工细节层，对标 08 v13f 白模精度）

> 批次：B1　模块：`modules/mod_B1_spd_keel.py`（在已验收的 v2 基础上增量深化，v2 快照已存 `modules/versions/spd_keel_v2.py`）
> 目标：冻结 v1/v2 全部 16 个既有对象不动，新增 4 个 L3 重工细节对象，使白模细节密度与 08 侧甲 v13f 达到同一档次。

## 1. 冻结清单（严禁改动，D018）

以下 v1 + v2 既有 16 个对象的外形、坐标、倒角与材质**完全冻结不变**：
- v1（11 个）：`SPD_core_01`、`SPD_cradle_01`、`SPD_cradle_rim_01`、`SPD_deck_fwd_01`、`SPD_deck_ramp_01`、`SPD_deck_mid_01`、`SPD_ribs_01`、`SPD_deck_aft_01`、`SPD_cheek_01`、`SPD_cheek_02`、`SPD_tail_01`
- v2（5 个）：`SPD_seam_baffle_01`、`SPD_rad_fins_01`、`SPD_conduit_01`、`SPD_cradle_detail_01`、`SPD_deck_hatches_01`

铁律不变：
- **只写** `modules/mod_B1_spd_keel.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或任何工具；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（所有顶点 `x >= 0.0`，无 `MIRROR`）。
- 全部新尺寸从 `spec.SPD_KEEL_L3` 读取，复用 `modules/ship_kit.py`。

## 2. 本轮增量清单（仅新增 4 个 L3 对象）

记 `K = spec.SPD_KEEL`，`L3 = spec.SPD_KEEL_L3`。

1. **`SPD_flank_armor_01`**（侧壁 45° 切角次级装甲叠板 + 侧壁散热百叶，挂 `BT["tiny"]` 倒角）
   - 遍历 `L3["flank_plates"]` 的每项 `(x_wall, thick, y0, y1, z0, z1, ch, has_louver)`：
     - 用 `kit.chamfer_rect(y0, y1, z0, z1, ch)` + `kit.prism_x(..., x_wall - 0.01, x_wall + thick, kit.GU)` 生成嵌入侧壁 10 mm 的 45° 切角叠板。
     - 若 `has_louver` 为真：在叠板中央区域（`y` 内缩 `22%`、`z` 内缩 `24%`）加一块深黑底框（`kit.BK`，`x ∈ [x_wall + thick - 0.004, x_wall + thick + 0.008]`）及 4 道横向斜百叶条（`kit.LG`，`x` 凸出至 `x_wall + thick + 0.018`），全部用 `kit.SB()` 收集。
     - 叠板外沿再加两条窄亮钢压条或定位块点缀（保持 70% 干净装甲面）。

2. **`SPD_side_pipes_01`**（沿前后侧颊顶面敷设的纵向液压管束 + 马鞍卡箍 + 端头接入座，挂 `BT["tiny"]` 倒角）
   - 遍历 `L3["side_pipes"]`（前单管 + 后双管）：
     - 每根管 `(xp, zp, r, mk)` 用 `kit.cyl_y(sb, xp, zp, y0, y1, r, 14, kit.GU if mk=="GU" else kit.LG)` 生成。
     - 每根管两端（`y0..y0+0.12`、`y1-0.12..y1`）用 `kit.box` 建嵌入主脊侧壁（`x_in..x_out`、`z_base-0.02..z_base+0.13`）的接入座（`kit.GU`）与亮钢法兰环（`kit.cyl_y`，`r+0.015`，`kit.LG`），保证管线两端干净收进结构、绝不悬空。
     - 按 `clamps_y` 在每个位置建重工马鞍卡箍座（`kit.box`，`x_in..x_out`，沿 Y 宽 `0.10 m`，`z_base-0.01..z_base+0.12`，材质 `kit.LG`）。

3. **`SPD_top_details_01`**（中后主脊中央重工检修盖 + 3 组护栏扶手 + 尾舱后立面接口板与航行红灯，挂 `BT["tiny"]` 倒角）
   - 中后主脊检修盖：读 `L3["mid_hatch"]`，用 `kit.chamfer_rect` + `kit.prism_z` 建 45° 切角主盖（`kit.GU`），顶面加亮钢外框条（`kit.LG`）与 1 处深黑拉手槽（`kit.BK`）。
   - 3 组护栏 U 型扶手：读 `L3["grab_rails"]`，每组由两根竖支腿（`kit.cyl_z`，`z_base - 0.01 .. z_base + lift`，`seg=12`）、一根顶横杆（`kit.cyl_y`，`yc - span/2 .. yc + span/2`，`z = z_base + lift`，`seg=12`）与两个底法兰座（`kit.box`，`kit.GU`）组成，杆身用 `kit.LG`。
   - 尾舱后立面接口板（贴在 `Y = K["y_tail_rear"]`）：读 `L3["tail_panel"]`，建深黑背板（`kit.BK`）、亮钢四边框（`kit.LG`）与 2 个水平并排的圆柱接口法兰（`kit.cyl_y`，`r=0.075`，`kit.LG`）；并在 `L3["tail_lamp"]` 处建圆柱灯座（`kit.GU`）+ 自发光航行红灯芯（`kit.RL`）。

4. **`SPD_bolts_01`**（全脊柱六角螺栓阵列，材质 `kit.LG`，**不挂 BEVEL**，省面数防微件倒角退化）
   - 用 `kit.hex_head(sb, m4, L3["bolt_af"], L3["bolt_rise"], kit.LG)` 在同一 `kit.SB()` 中布置规整对称螺栓排（全部 `x >= 0.05`，避开分缝 `±0.18 m` 与扶手）：
     - 高位护栏顶面（`X = 2.26, Z = 6.758`，朝 `+Z`）：沿 `y_seam_3+0.30 .. y_main_rear-0.45` 按 `bolt_pitch` 排布（跳过 `grab_rails` 周围 `±0.35 m`）。
     - 前段护栏顶面（`X = 2.36, Z = 5.648`，朝 `+Z`）：沿 `y_seam_1+0.30 .. y_seam_2-0.30` 按 `bolt_pitch` 排布。
     - 圆环护圈顶面（`R = 2.30, Z = 5.948`，朝 `+Z`）：沿 `θ ∈ [12°, 168°]` 均匀分布 `L3["rim_bolts"]`（10 颗）。
     - 侧壁主缝边缘与叠板四角（朝 `+X`，`x = x_wall + thick - 0.002`）：每块 `flank_plates` 的 4 个内缩角位各 1 颗螺栓（5 块 × 4 = 20 颗）。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后跑无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_spd_keel.py spd_keel_v3 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 半侧**：求值后 `min_x >= -0.001`、`max_x <= 3.50`，无任何 `MIRROR`。
3. **v1/v2 冻结不变**：原有 16 个对象包围盒与 v2 一致（偏差 `<= 0.005 m`），总包围盒 `X ∈ [0.0, 3.45]`、`Y ∈ [-10.204, 20.42]`、`Z ∈ [4.549, 6.89]`。
4. **面数可控**：单侧总三角面 `<= 29,000`（20 对象），`SPD_flank_armor_01` / `SPD_side_pipes_01` / `SPD_top_details_01` 保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/spd_keel_v3_{side,top,front,oblique,close}.png` 与 `build/samples/spd_keel_v3.blend` 全部落盘，回报 JSON 摘要。
