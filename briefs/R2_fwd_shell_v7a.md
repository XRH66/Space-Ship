# 派活薄单：R2 · `FWD_wedge` v7a（`FWD_shell` 阶梯前高甲板 + 后低肩带 + 保角外廓 + 侧颊）

> 依据：`DECISIONS.md` D040、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §3.4A/B、§4.2(2)、§6 R2。
> 全部坐标读取 `spec.FWD_SHELL_V2`、`spec.SPD_KEEL_V4`、`spec.INTERFACES`（Z 一律 `spec.z_of_px` 基准）；**主壳禁止圆弧，全用保角折面 + 三级折脊**。

## 1. 写作用域与本轮边界

- **只改**：`modules/mod_B1_fwd_wedge.py`（只重构橙色外蒙皮 `FWD_shell`：`FWD_deck_fwd` / `FWD_deck_aft` / `FWD_cheek` 与表层刻线/短排热缝）。
- **本轮不动**：
  1. `FWD_bow_wedge_01` 的驾驶舱开放口（顶檐 `Y -22.62..-17.55, Z 4.18..4.78`、窗台 `Z 1.15..1.72`、后隔墙 `Y -17.60`）**100% 冻结**；
  2. `FWD_core_fwd_01` 与 `FWD_core_mid_01` **本轮保持原样不动**（R4 再掏空并加 `FWD_aux_pod`）；
  3. 禁止改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`。

## 2. 冻结接口（严禁相交）

| 项 | 冻结范围（`spec.INTERFACES`） |
|---|---|
| `B2_cockpit` 檐/框/玻璃/内构 | `Y <= -17.55`（檐顶 `4.78`）；新甲板起点 **`Y >= -17.55`** |
| `CPK_ext_tools_01` 外挂工具杆 | `X 2.4633..4.7711, Y -21.0064..-12.7035, Z 1.255..5.07`（侧颊避让或外廓包覆清隙） |
| `SPD_keel` v4a 外墙 + 30 mm 缝 | Z1 (`Y -10.20..-4.69`): 内沿 `X = 2.68`；Z2 (`-4.69..0.83`): `X = 2.33`；Z3/Z4 (`0.83..7.90`): `X = 2.28` |
| `MID_08` | `X >= 7.0922, Y >= -3.7506`（后低肩带最宽处 `X = 6.40`，自然避让） |

## 3. 构件清单与建法（全部读 `spec.FWD_SHELL_V2`）

| 构件名 | 层 | 坐标 / 尺寸 | 建法（禁止圆弧/复杂布尔） | 材质 |
|---|---|---|---|---|
| `FWD_deck_fwd_01` | L3 | `Y -17.55..-10.20`（前高甲板前段）：**D1** `(-18.0, 5.00)→(-14.0, 5.17)` (`2.4°`) + **D2** `(-14.0, 5.17)→(-10.20, 5.44)` (`4.9°`)，**Y=-14.0 软折脊不开缝**；冠部 `X 0..2.90` 平 → `27°` 边切 `(2.90..3.60)` → 平台 `X 3.60..3.95 (Z≈5.20)` → `20°` 外坡；外廓保角顶点 `(-17.55, 3.50)→(-17.10, 3.80)→(-17.00, 4.08)→(-16.70, 4.17)→(-10.20, 5.15)`；板厚 `0.32 m` | 分凸块 `extrude_y` + `polytope_from_planes`（冠/边切/外坡/保角外廓均为平面切） | `M_Orange` |
| `FWD_deck_fwd_02` | L3 | `Y -10.20..-6.20`（前高甲板中段，与前段在 `Y=-10.20` 开二级缝 `30 mm`）：内沿避开脊柱 Z1 (`X >= 2.68`)；顶面延续 `5.44→5.28`，外坡 `20°`；外廓直线 `(-10.20, 5.15)→(-6.20, 5.82)`；**后端 `Y=-6.20` 做台阶面后倾 `15°`**（顶 `5.28` 落到后低肩带 `4.81`，Δz `0.47 m`） | 凸块 `extrude_y` + `polytope_from_planes` | `M_Orange` |
| `FWD_deck_aft_01` | L3 | `Y -6.20..+4.50`（后低肩带前段）：顶面平面 `(-6.20, 4.81)→(4.50, 4.72)`；内沿贴 `SPD` 外墙 `+30 mm`（Z1 `2.68` / Z2 `2.33` / Z3/Z4 `2.28`）；外廓保角三折收分 `(-6.20, 5.82)→(-3.73, 6.40)→(-2.40, 6.12)→(-1.02, 5.57)→(1.46, 4.80)→(3.00, 4.74)→(4.50, 4.74)`；`X > 5.10` 外坡 `20°`；板厚 `0.32 m`，外沿立面高 `0.30 m` | 按凹角拆 2–3 凸块 `extrude_z` + `polytope_from_planes`，块间留 `25 mm` 二级缝 | `M_Orange` |
| `FWD_deck_aft_02` | L3 | `Y +4.50..+7.90`（后低肩带后段）：顶面平面 `(4.50, 4.72)→(7.90, 4.86)`；内沿 `X = 2.28`；外廓平行 `X = 4.74` 到 `Y = 7.26`，后 **`65°` 直切到 `(7.90, 3.34)`**；板厚 `0.32 m` | `extrude_z` + `polytope_from_planes` | `M_Orange` |
| `FWD_cheek_01` | L3 | 沿前高甲板外折脊下方（`Y -17.55..-6.20`）内倾 `11°` 落至唇口 `Z = 3.25`（与下层结构留 `0.25 m` 一级暗缝）；`Y > -6.20` 肩带外沿悬挑立面高 `0.30 m` 下方敞开露 TRS | `extrude_y` + `polytope_from_planes` | `M_Orange` |
| `FWD_shell_details_01` | L3 | 沿用 v6 的三级刻线、短排气狭缝与 2–3 处齐平快拆盖板（避开所有新折脊与 `Y=-6.20` 台阶；保持 70%+ 干净大折面） | `box` + `chamfer_plane` | `M_Orange` / `M_Black` / `M_Gunmetal` |

## 4. 倒角与规范

- 按 `spec.SHIP_LAYERS["crease_tiers"]` 分级倒角：`BEVEL` 修改器使用 `WEIGHT` 或 `VGROUP`（软折脊 `35 mm` / 硬折脊 `60 mm` / 缝边 `20 mm`）+ `WEIGHTED_NORMAL`，不塌陷。
- 凹形外廓一律拆成凸块并集 + 真实二级缝，不做布尔并。

## 5. 自测与验收标准（全过才交付）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v7a --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 28000`。
2. 俯视保角外廓顶点与 `spec.FWD_SHELL_V2["plan_outer_yx"]` 偏差 `<= 0.10 m`；`Y = -6.20` 处台阶高差 `0.47 ± 0.03 m`；后端 `Y <= 7.95`（彻底删掉旧版伸到 `Y=11.40` 的长条肩带）。
3. 网格级 BVH 检验与 `build/epochs/std_B2_cockpit_clay.blend`（除既有冻结 `FWD_bow_wedge_01` 接缝外）零相交。
4. 交付 `build/samples/fwd_wedge_v7a.blend` 与四视图 `renders/sample/fwd_wedge_v7a_{side,top,front,oblique}.png`。
