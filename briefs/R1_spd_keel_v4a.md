# 派活薄单：R1 · `SPD_keel` v4a（分区变宽本体 + 爬坡两平面 + 桥盖 + 护轨 + 尾槽墙）

> 依据：`DECISIONS.md` D040、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §3.4C/D、§4.1、§6 R1。
> 全部坐标与尺寸读取 `spec.SPD_KEEL_V4`（Z 一律 `spec.z_of_px` 基准）；**旧等宽 3.10 m 本体与旧侧颊可彻底删除重写**。

## 1. 写作用域与本轮边界

- **只改**：`modules/mod_B1_spd_keel.py`
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`（样件只由 `tools/run_module.py` 落盘）。
- **本轮不做管线**：`S1/S2/S3`、`C0/C1/C2` 与散热槽 11 根细管留在 **R3**（等 R2 新甲板就位后再贴合）。

## 2. 冻结接口（不得漂移）

| 项 | 冻结值 |
|---|---|
| 圆环圆心 | `(0.0, -7.50)` |
| 安装裙底 `z_skirt` | `4.55`（**裙边不外伸**，保持竖直落底） |
| 纵向起止 | `y_front = -10.20`，`y_tail_rear = 20.35` |
| 引擎避让 | `Y >= 10.54` 时，全部构件 `X < 3.55` |
| 对称面 | 只建 `+X` 右舷，无 `MIRROR` 修改器；`X=0` 用 `chamfer_plane((0,0,0), (-1,0,0))` 切平封闭 |

## 3. 构件清单与建法（全部读 `spec.SPD_KEEL_V4`）

| 构件名 | 层 | 坐标 / 尺寸（`spec.SPD_KEEL_V4`） | 建法（禁止自选复杂布尔） | 材质 |
|---|---|---|---|---|
| `SPD_body_z1` | L1 | `Y -10.20..-4.69`，外墙 `X 2.65`，顶 `5.65`，底 `4.55`；前外角 45° 切肩 + 圆井 `r=2.12` 井底 `5.30` | `extrude_y` + `polytope_from_planes` + 圆柱井 `cut` | `M_Gunmetal` |
| `SPD_body_z2` | L1 | `Y -4.69..0.83`，外墙 `X 2.30`，顶 `5.61`，底 `4.55`；前端与 Z1 交界留 `30 mm` 缝 + 45° 斜接过渡 | `extrude_y` + `polytope_from_planes` | `M_Gunmetal` |
| `SPD_body_z3` | L1 | `Y 0.83..4.37`，本体半宽 `1.95`（含护轨外缘 `2.25`），爬坡两平面：**16.3°** `(Y 0.30, Z 5.66)→(Y 3.15, Z 6.54)` + **10.9°** `(Y 3.15, Z 6.54)→(Y 4.37, Z 6.77)`；在 `16.3°` 主坡内开散热槽 `Y 0.90..3.00, X 0..0.95, 深 0.30`（槽底平行主坡，本轮空槽留给 R3 装管） | `extrude_y` + `polytope_from_planes`（两斜平面切）+ 斜盒 `cut` 槽 | `M_Gunmetal` |
| `SPD_body_z4` | L1 | `Y 4.37..11.42`，本体半宽 `1.95`，高台顶 `6.77`（中央槽面 `6.46`）；Y 10.2..11.4 设 1 处斜百叶桥 | `extrude_y` + `polytope_from_planes` | `M_Gunmetal` |
| `SPD_body_z5` | L1 | `Y 11.42..16.60`，**开口尾槽**：槽口 `X 0..1.13`，槽底 `5.55`，槽墙 `X 1.13..2.10`，**墙顶 `6.10`**（D040-2 读法 B）；槽内侧 3 道竖肋 | `extrude_y` + `box` 竖肋（不用布尔挖槽） | `M_Gunmetal` / `M_Black` |
| `SPD_body_z6` | L1 | `Y 16.60..20.35`，外墙自 `2.10` 线性斜收到 `1.75`，顶 `6.05`；含 `16.60..18.40` 排热格栅腔 + `18.40..20.35` U 形 `Ø0.10` 护杠收口 | `extrude_y` + `polytope_from_planes` + `tube_path` | `M_Gunmetal` / `M_LabelGrey` |
| `SPD_baffles` | L1 | Z1–Z6 各 `30 mm` 主缝内侧深黑挡板（内缩 `60 mm`，跨缝 `±40 mm`） | `extrude_y` / `box` | `M_Black` |
| `SPD_top_plate` | L3 | Z2–Z4 顶面 `0.18 m` 厚顶板，外廓内收 `0.15 m`；Z1 前端做前掠尖角；沿坡面处用同斜平面切 | `box` + `polytope_from_planes` | `M_Gunmetal` |
| `SPD_ring` | L3 | 圆心 `(0, -7.50)`，外半径 `2.48` / 井 `2.12`，高 `5.95`；井内加同心转环 + 8 径向锁块（+X 半周 4 块） | `revolve_z` + `box` | `M_Gunmetal` / `M_LabelGrey` |
| `SPD_ring_bridge` | L3 | `X 0..2.75, Y -7.90..-6.70`，顶 `6.27`，两肩 45° 切角、中央纵筋、前后各 2 锁耳；桥下与圆环留 `0.10 m` 暗缝 | `box` + `polytope_from_planes` | `M_Gunmetal` |
| `SPD_rail` | L3 | `X 1.95..2.25`，沿 Z3–Z4（跟坡面升到高台），高出本体 `+0.12`，外侧 `30°` 倒棱（形成正视双峰） | `extrude_y` + `polytope_from_planes` | `M_Gunmetal` |
| `SPD_ledge` | L1 | Z2 管台 `X 2.30..2.80, Z 4.55..5.25`；Z4–Z5 管台 `X 2.25/2.10..2.80, Z 4.55..5.40`；低台 `X 2.80..3.20, Y 7.00..15.80, Z 4.55..5.05`；`SPD_wye_seat` `Y 4.60..5.40, X 2.25..3.40, Z 4.55..5.30` | `box` + `chamfer_plane` | `M_Gunmetal` |
| `SPD_aft_underframe` | L1 | `X 0..3.50, Y 10.20..20.35, Z 2.50..4.55`（带纵向槽与底切角，严格 `X < 3.55`） | `extrude_y` + `chamfer_plane` | `M_Black` / `M_Gunmetal` |

## 4. 倒角与规范

- 主壳板全棱倒角用 `BEVEL` 修改器（`WEIGHT` 或 `VGROUP` 分级：`medium 35 mm` 软折脊 / `large 60 mm` 硬折脊 / `small 20 mm` 缝边）+ `WEIGHTED_NORMAL`，不塌陷。
- 所有外墙交界做 45° 斜接，**禁止阶梯裸露方块**。

## 5. 自测与验收标准（全过才交付）

跑无头构建与自测：
```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_spd_keel.py spd_keel_v4a --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 30000`。
2. 6 区外墙半宽实测与 `spec.SPD_KEEL_V4["zones"]` 偏差 `<= 0.05 m`；Z4 高台顶 `6.77 ± 0.02 m`；Z5 尾槽墙顶 `6.10 ± 0.02 m`；`Y >= 10.54` 处全件 `max_x < 3.55`。
3. 交付 `build/samples/spd_keel_v4a.blend` 与四视图 `renders/sample/spd_keel_v4a_{side,top,front,oblique}.png`，输出一行完整实测数据。
