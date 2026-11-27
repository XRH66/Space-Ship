# 派活单：B1 `ENG_housing` 尾部对称主引擎舱总成 — v3（L3 第二遍细节深化，对标 08 v13f）

> 批次：B1　模块：`modules/mod_B1_eng_housing.py`（在已验收的 v2 基础上增量深化，v2 快照已存 `modules/versions/eng_housing_v2.py`）
> 目标：冻结 v1+v2 全部 12 个既有对象不动，新增 4 个 L3 重工细节对象，使尾部主引擎舱达到 08 v13f / SPD_keel v3 同等白模精细度。

## 1. 冻结清单（严禁改动，D018）

以下 v1+v2 既有 12 个对象外形、坐标、倒角与材质**完全冻结不变**：
- v1（7 个）：`ENG_upper_fwd_01`、`ENG_upper_aft_01`、`ENG_main_pod_01`、`ENG_aft_block_01`、`ENG_pylon_01`、`ENG_seam_collar_01`、`ENG_liner_01`
- v2（5 个）：`ENG_intake_vanes_01`、`ENG_top_grille_01`、`ENG_pod_louvers_01`、`ENG_nozzle_frame_01`、`ENG_upper_panels_01`

铁律不变：
- **只写** `modules/mod_B1_eng_housing.py`（禁止改 `spec.py`、`modules/ship_kit.py` 或其他模块；不要调 `tools/gui_open.py`）。
- 只建 **+X 右舷**（所有顶点 `x >= 3.54`，无 `MIRROR`）。
- 全部新尺寸从 `spec.ENG_HOUSING_L3` 读取，复用 `modules/ship_kit.py`。

## 2. 本轮增量清单（新增 4 个 L3 对象）

记 `E = spec.ENG_HOUSING`，`L3 = spec.ENG_HOUSING_L3`。

1. **`ENG_pod_armor_01`**（`A1.A` 主推进舱外侧面上下 45° 切角次级装甲叠板 + 嵌入式拉手槽 + 警示细条，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 遍历 `L3["pod_plates"]` 的上下两块 `(y0, y1, z0, z1, ch, thick, has_handle)`：
     - 用 `kit.chamfer_rect(y0, y1, z0, z1, ch)` + `kit.prism_x(..., 8.81, 8.82 + thick, kit.GU)` 建嵌入侧壁 10 mm 的 45° 切角主叠板；
     - 每块板前缘靠近 `y0 + 0.35` 处加一条竖向 `kit.WH` 白色细警示标识条（宽 `0.18 m`，厚 `0.008 m`），后缘靠近 `y1 - 0.65` 处加一处深黑嵌入式拉手槽（`kit.BK` 底 + `kit.LG` 亮钢外框）。

2. **`ENG_pipes_01`**（上引擎舱与外侧主推进舱之间外露双管燃油/冷却管束 + 5 组卡箍与法兰，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 读 `p = L3["eng_pipes"]`：
     - 两根纵向圆柱主管（`kit.cyl_y`，`seg=14`）从 `y0` 到 `y1`；
     - 两端（`y0..y0+0.14` 与 `y1-0.14..y1`）建嵌入挂架的接入块（`kit.GU`）与亮钢法兰环（`kit.LG`）；
     - 按 `clamps_y` 建 5 组重工马鞍卡箍座（`kit.LG`，沿 Y 宽 `0.12 m`，`x ∈ [p["x_in"], p["x_out"]]`，`z ∈ [p["z_base"]-0.02, p["z_base"]+0.20]`）。

3. **`ENG_aft_details_01`**（尾块外侧面 8 联散热百叶窗 + 尾航行红灯 + 上前舱顶面重工检修盖，挂 `BT["tiny"]` 倒角 `segments=2, angle_deg=50.0`）
   - 尾块外侧面（`X = 8.85`）：读 `v = L3["aft_side_vent"]`，建 45° 切角外框（`kit.GU`，凸出至 `8.885`）+ 深黑底（`kit.BK`）+ 8 道水平亮钢百叶条（`kit.LG`）。
   - 尾航行红灯：读 `lp = L3["aft_lamp"]`，在 `Y = lp["y"]` 后壁建圆柱灯座（`kit.GU`）+ 自发光红灯芯（`kit.RL`）。
   - 上前舱顶面检修盖：读 `L3["upper_hatches"]`，用 `kit.chamfer_rect` + `kit.prism_z` 建 45° 切角检修盖（`kit.GU`）+ 亮钢边框（`kit.LG`）+ 深黑拉手槽（`kit.BK`）。

4. **`ENG_bolts_01`**（全引擎舱六角螺栓阵列，材质 `kit.LG`，**不挂 BEVEL**）
   - 用 `kit.hex_head` 在同一 `kit.SB()` 中布置规整螺栓（`af = L3["bolt_af"]`, `rise = L3["bolt_rise"]`）：
     - `ENG_pod_armor_01` 上下两块叠板上下边缘按 `bolt_pitch` 排布（朝 `+X`，`x = 8.863`）；
     - `ENG_upper_panels_01` 两块上舱侧叠板四角（朝 `+X`，`x = 6.293`）；
     - 尾喷口外唇框四角与四边中点（朝 `+Y`，`y = 22.888`）；
     - 橙色上罩顶部散热格栅框四角（朝 `+Z`，`z = 6.718`）。

## 3. 自检与验收硬指标（5 条，全部须通过）

写完后运行无头构建与出图：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py eng_housing_v3 --samples=48 --res=1600x900 --views=side,top,front,oblique,close
```

必须全部满足：
1. **网格零缺陷**：`nonmanifold == 0`、`degenerate == 0`、`bad_material_slots == []`。
2. **严格 +X 与避让**：`min_x >= 3.54`、`max_x <= 8.92`、`min_y >= 10.40`、`max_y <= 22.96`，无 `MIRROR`。
3. **v1+v2 冻结不变**：原有 12 个对象包围盒不变（偏差 `<= 0.005 m`）。
4. **面数可控**：单侧总三角面 `<= 28,000`（16 对象），新增 3 个外露细节对象保留未塌陷 `BEVEL + WEIGHTED_NORMAL`。
5. **出图完整**：`renders/sample/eng_housing_v3_{side,top,front,oblique,close}.png` 与 `build/samples/eng_housing_v3.blend` 全部落盘，回报 JSON 摘要。
