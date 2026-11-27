# 派活单：B1 `SPD_keel` 中轴脊柱主龙骨 — v2（L2.5 结构深化 + 主缝封光）

> 批次：B1　模块：`modules/mod_B1_spd_keel.py`（在已验收的 v1 基础上增量深化，v1 快照已留档 `modules/versions/spd_keel_v1.py`）
> 目标：保持 v1 全部 11 个主壳外廓完全冻结不变，增量完成 4 项聚焦 L2.5 结构件 + 缝隙封光。

## 1. 冻结清单（严禁改动，D018）

以下 v1 既有 11 个对象的外形、坐标、截面、倒角与材质**一字不改**：
- `SPD_core_01`、`SPD_cradle_01`、`SPD_cradle_rim_01`
- `SPD_deck_fwd_01`、`SPD_deck_ramp_01`、`SPD_deck_mid_01`、`SPD_ribs_01`、`SPD_deck_aft_01`
- `SPD_cheek_01`、`SPD_cheek_02`、`SPD_tail_01`

同样严守：
- **只写** `modules/mod_B1_spd_keel.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或任何工具；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（所有求值顶点 `x >= 0.0`，无任何 `MIRROR` 修改器）。
- 全部新参数一律从 `spec.SPD_KEEL` 与 `spec.SPD_KEEL_L25` 读取，禁止硬编码。

## 2. 本轮增量清单（仅新增 5 个清晰结构对象）

记 `K = spec.SPD_KEEL`，`L25 = spec.SPD_KEEL_L25`。每个新增构建函数写一行注释 `# 功能 | 位置依据 | 装配方式`。

1. **`SPD_seam_baffle_01`**（4 条主缝内侧深黑隔框挡板，材质 `kit.BK`，不挂倒角）
   - 作用：彻底封死正侧视下缝 3 / 缝 4 上段微透天光。
   - 在 `y_seam_1`、`y_seam_2` 处各用 `L25["baffle_fwd_xz"]` 沿 Y 拉伸 `[y_seam - hy, y_seam + hy]`（`hy = L25["baffle_half_y"]` = 0.040 m）；在 `y_seam_3`、`y_seam_4` 处各用 `L25["baffle_aft_xz"]` 沿 Y 拉伸 `[y_seam - hy, y_seam + hy]`。
   - 用同一 `kit.SB()` 收集 4 块独立闭合体落成一个对象 `SPD_seam_baffle_01`（4 块互不重叠，严格内缩外壳 60 mm，且两端在 `X=0` 封闭平齐）。

2. **`SPD_rad_fins_01`**（中段散热仓 `bay_rad` 散热鳍片阵列与压紧框，挂 `BT["tiny"]` 倒角）
   - 范围：`bay = K["bay_rad"]`（`y0..y1`，`x_half = 1.32`），全部结构高度严格控制在 `Z <= 5.86 m`（低于斜坡前缘 5.90 m，绝不冒出斜坡）。
   - 用同一 `kit.SB()` 构造三层多材质装配（独立闭合壳，不互相布尔，不共面）：
     - 黑背衬底板（`kit.BK`）：`X ∈ [0.0, bay["x_half"] - 0.02]`、`Y ∈ [bay["y0"] + 0.03, bay["y1"] - 0.03]`、`Z ∈ L25["rad_liner_z"]`（5.59..5.64）。
     - 10 道纵向散热鳍片（`kit.GU`）：`i = 0..9`，`xc = rad_fin_x0 + i * rad_fin_pitch`，宽 `rad_fin_w`（0.036 m），`Y ∈ [bay["y0"] + 0.14, bay["y1"] - 0.14]`，`Z ∈ L25["rad_fin_z"]`（5.63..5.83）；注意首片 `xc - w/2 = 0.052 > 0`，不碰 `X=0`。
     - 3 道横向压紧钢条（`kit.LG`）：位于 `bay["y0"] + 0.10`、`0.5*(y0+y1)`、`bay["y1"] - 0.10`，沿 Y 宽 `rad_bar_w`（0.14 m），`X ∈ [0.0, bay["x_half"] - 0.02]`，`Z ∈ L25["rad_bar_z"]`（5.80..5.86）。

3. **`SPD_conduit_01`**（尾管束仓 `bay_conduit` 3 根高压主管线 + 3 组卡箍 + 两端法兰，挂 `BT["tiny"]` 倒角）
   - 范围：`bay = K["bay_conduit"]`（`y0..y1`，`x_half = 1.25`）。
   - 用同一 `kit.SB()` 构造：
     - 黑背衬底板（`kit.BK`）：`X ∈ [0.0, bay["x_half"] - 0.01]`、`Y ∈ [bay["y0"] + 0.02, bay["y1"] - 0.02]`、`Z ∈ L25["conduit_liner_z"]`（5.94..6.00）。
     - 3 根纵向圆柱主管（`kit.cyl_y`，`seg=16`）：按 `L25["conduit_pipes"]` 读 `(xc, zc, r, mat_key)`（`"GU" -> kit.GU`, `"LG" -> kit.LG`），沿 Y 从 `bay["y0"] + 0.02` 到 `bay["y1"] - 0.02`。
     - 每根管两端各加一道法兰环（`kit.cyl_y`，半径 `r + conduit_flange_dr`，长 `conduit_flange_len`，材质 `kit.LG`，起止分别在 `y0+0.02..y0+0.10` 与 `y1-0.10..y1-0.02`）。
     - 3 组横向重工卡箍座（`kit.GU`）：按 `L25["conduit_clamp_fracs"]`（0.25/0.50/0.75）定位 `yc`，沿 Y 宽 `conduit_clamp_w`（0.16 m），`X ∈ [0.0, bay["x_half"] - 0.01]`，`Z ∈ L25["conduit_clamp_z"]`（5.99..6.33），并在顶面加一条窄亮钢压片（`kit.LG`，`Z ∈ [6.33, 6.36]`，沿 Y 宽 `0.08 m`）。

4. **`SPD_cradle_detail_01`**（圆环护圈外缘 4 处承力耳座 + 井底低矮装配阶台，挂 `BT["tiny"]` 倒角）
   - 4 处耳座：按 `L25["cradle_lug_degs"]`（25°/65°/115°/155°）绕 `(0.0, K["y_ring_c"])` 布置，每处为局部定向块（沿径向 `L25["cradle_lug_r"]` = `2.42..2.60 m`，切向宽 `L25["cradle_lug_w"]` = `0.26 m`，`Z ∈ L25["cradle_lug_z"]` = `5.58..5.88 m`，材质 `kit.GU`），顶部加一块略内收的亮钢锁片（`kit.LG`，`Z ∈ [5.88, 5.91]`）。严格保证 `r_out = 2.60 <= 2.62` 不悬挑。
   - 井底承力环台与内底盘（同心 `(0.0, K["y_ring_c"])`，`θ ∈ [0, π]` 半周 `K["ring_segs"]` = 24 段，两端在 `X=0` 封口成独立流形）：
     - 承力阶台环（`kit.GU`）：`R ∈ L25["well_ring_r"]`（1.25..1.85 m），`Z ∈ L25["well_ring_z"]`（5.29..5.42 m），顶外棱 45° 倒棱 `0.04 m`。
     - 中央深黑底盘（`kit.BK`）：半圆盘 `R = 1.25 m`，`Z ∈ L25["well_disc_z"]`（5.28..5.34 m），`X=0` 弦边封闭。

5. **`SPD_deck_hatches_01`**（前平台 2 块对称嵌入式检修盖 + 尾降阶 1 块检修盖，挂 `BT["tiny"]` 倒角）
   - 前平台 2 块：读 `L25["fwd_hatches"]`，每块用 `kit.chamfer_rect(x0, x1, y0, y1, ch)` + `kit.prism_z(..., z0, z1, kit.GU)` 建 45° 切角盖板，顶面靠近后缘加一条浅亮钢标识压条（`kit.LG`，厚 `0.015 m`）和一条深黑拉手槽块（`kit.BK`）。
   - 尾降阶 1 块：读 `L25["tail_hatch"]`，右侧外两角切 45°（`ch=0.14`）、左侧 `X=0` 保持平直封闭，用 `kit.prism_z(..., z0, z1, kit.GU)`，顶面加一条中央亮钢压条（`kit.LG`，`X ∈ [0.0, 0.35]`，厚 `0.015 m`）。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后跑无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_spd_keel.py spd_keel_v2 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 半侧**：求值后 `min_x >= -0.001`、`max_x <= 3.50`，无任何 `MIRROR` 修改器。
3. **v1 冻结不变**：总包围盒与 v1 一致（`X ∈ [0.0, 3.45]`、`Y ∈ [-10.204, 20.353]`、`Z ∈ [4.549, 6.760]`，偏差 `<= 0.005 m`），且原有 11 个对象名字与包围盒不变。
4. **面数可控**：总三角面 `<= 22,000`（单侧 16 对象），所有外露可见对象保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/spd_keel_v2_{side,top,front,oblique,close}.png` 与 `build/samples/spd_keel_v2.blend` 全部成功落盘，回报 JSON 摘要。
