# 派活薄单：R5 · 新建 `TRS_mid`（中段露空跨接桁架总成 `modules/mod_B3_trs_mid.py`）

> 依据：`DECISIONS.md` D040、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §4.2(3)、§5、§6 R5。
> 全部坐标读取 `spec.TRS_MID` 与 `spec.INTERFACES["MID_08"]`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与边界

- **新建**：`modules/mod_B3_trs_mid.py`，导出标准入口 `build(ctx)`（与 `mod_B1_*.py` 签名一致：接收 `ctx = {"spec", "collection", "side", "batch"}`，返回对象名列表；只建 `+X` 右舷，无 `MIRROR`）。
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、其他 `mod_*.py`、读写 `.blend`。

## 2. 接口范围（严防穿模）

| 边界 | 精确坐标（`spec.TRS_MID` / `spec.INTERFACES["MID_08"]`） |
|---|---|
| 内侧（贴 `FWD_core_wall`） | `X_in = 4.35`（桁架墙贴壁，端板可埋入 ≤ 20 mm） |
| 外侧（贴 `MID_08` 内框） | 主体严格 `X <= 7.06`（08 shoulder/cap 内缘实测 `7.0922`，留 `32 mm` 缝）；仅横框端板/螺栓垫伸至 `7.09` 挂接 |
| 纵向 | `Y -3.70..+10.20` |
| 顶面清隙 | 上纵梁 `Z 3.80..4.30`（位于 `X 4.35..4.75`）；横框上弦 **`Z 3.80..4.18`**（避让 `Y=-2.0` 处 `20°` 甲板外坡底） |

## 3. 构件清单与建法（全部读 `spec.TRS_MID`）

| 构件名 | 层 | 坐标 / 尺寸 | 建法 | 材质 |
|---|---|---|---|---|
| `TRS_wall_01` | L1 | 侧向 Warren 桁架墙：`X 4.35..4.75, Z 0.00..4.30, Y -3.70..+8.10`；5 个横框站位各 1 根竖杆（`0.24×0.30`）+ 每开间 1 根 Y–Z 箱形斜撑（`0.20×0.25`）+ 节点板 | `box` / 倾斜 `tube_path` 方管 | `M_Gunmetal` |
| `TRS_long_beams_01` | L1 | 低位主纵梁 `X 4.35..4.80, Z 0.00..0.45, Y -3.70..+8.10`（箱梁 `0.45×0.45`）+ 上纵梁 `X 4.35..4.75, Z 3.80..4.30, Y -3.70..+8.10`（箱梁 `0.40×0.50`） | `extrude_y` + `chamfer_plane` | `M_Gunmetal` |
| `TRS_frames_01` | L1 | **5 道横框** `Y = -2.00 / +0.90 / +3.40 / +6.50 / +7.70`：每道含上弦 I 梁（`Z 3.80..4.18`）+ 下弦（`Z 1.00..1.30`）+ 1 根 K 斜撑（从 `X 4.75` 跨到 `7.06`）+ 外端 4 螺栓挂接板（到 `7.09`）；**主框 `Y = +3.40` 做成 `1.00 m` 宽重型双腹板箱框**（对齐俯视实测 1.0 m 主柱） | `box` + 斜撑 + 法兰 | `M_Gunmetal` / `M_LabelGrey` |
| `TRS_brace_plan_01` | L1 | 上弦平面交叉圆管斜撑（`Ø0.16` + 节点板），布在 `Y -2.00→+0.90` 与 `+3.40→+6.50` 两个开间（俯视露空带核心读层） | `tube_path` + `box` 节点板 | `M_LabelGrey` / `M_Gunmetal` |
| `TRS_sill_01` | L1 | 08 底槛轨 `X 6.75..7.06, Z 0.00..0.30, Y -3.70..+7.45` 承托下弦 | `extrude_y` | `M_Gunmetal` |
| `TRS_pipes_01` | L2 | 2 根纵向露空主管 `(X 5.40, Z 2.20, Ø0.24)` 与 `(X 6.15, Z 2.60, Ø0.18)`，`Y -3.50..+9.00`，每道横框处 1 个管箍支架 | `tube_path` + `box` 管箍 | `M_LabelGrey` / `M_Gunmetal` |
| `TRS_catwalk_01` | L2 | 横框 3–4 之间（`Y 3.90..6.00, X 5.05..6.25, Z 1.30`）：`1.20 m` 宽格栅踏板 + `Ø0.05` 护栏 | `box` 格栅条 + `tube_path` 护栏 | `M_Black` / `M_LabelGrey` |
| `TRS_cap_arm_01` | L1 | 08 端盖悬臂：`Y 8.60..10.20, Z 3.30..4.20, X 4.35..7.09`，箱梁 `0.70×0.90` + 上下三角加劲板，挂接 `MID_cap_01` 内面 | `box` + `polytope_from_planes` | `M_Gunmetal` |

## 4. 自测与验收标准（全过才交付）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B3_trs_mid.py trs_mid_v1 --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 28000`。
2. `X` 范围 `4.33..7.10`，`Y` 范围 `-3.75..10.22`；与 `build/epochs/mid08_epoch1_clay_done.blend` 网格级 BVH 除端板挂接面外零穿模。
3. 交付 `modules/mod_B3_trs_mid.py`、`build/samples/trs_mid_v1.blend` 与四视图 `renders/sample/trs_mid_v1_{side,top,front,oblique}.png`。
