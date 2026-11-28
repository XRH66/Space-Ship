# 派活薄单：R8 · 新建 `LDG_fwd`（舰首腹下重工起落滑撬与公用机械架 `modules/mod_B6_ldg_fwd.py`）

> 依据：`Design.jpg`、`spaceship_structural_diagram.jpg`（`02. LOWER UTILITY & SENSOR CHIN`）、实测局部图 `gate/crops/ldg_fwd_side_crop.png` & `ldg_fwd_front_crop.png`、规格 `spec.LDG_FWD`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与接口

- **新建**：`modules/mod_B6_ldg_fwd.py`，导出标准入口 `build(ctx)`（只建 `+X` 右舷，无 `MIRROR`；中轴 `X=0` 用 `chamfer_plane((0,0,0), (-1,0,0))` 切平封闭，由 `build_ship.py` 统一镜像）。
- **生根与避让**：
  - 顶部埋入 `FWD_core_floor`（`Z = -3.30`）至 `Z = -3.25`（50 mm 实打实生根，零悬空）；
  - 全件严格控制在 `X <= 2.30 m`（避开外侧 `FWD_aux_pod` 与双侧下推进器）；
  - 禁止改 `spec.py`、`modules/ship_kit.py`、其他 `mod_*.py`、读写 `.blend`。

## 2. 构件清单与建法（全部读 `spec.LDG_FWD`）

| 构件名 | 层 | 坐标 / 尺寸 | 建法 | 材质 |
|---|---|---|---|---|
| `LDG_core_01` | L1 | 中央深炭公用机匣：`X 0..1.40, Y -16.80..-11.80, Z -5.45..-3.25`；前脸内凹加 5 道横向重工加强肋，外侧加立柱与凹框（`X 1.40..2.10`）；前端上肩 45° 斜切 | `extrude_y` + `polytope_from_planes` + `box` 肋 | `M_Gunmetal` / `M_Black` |
| `LDG_upper_shelf_01` | L2 | 前探公用保险杠台（位于 `FWD_aux_pod` 正下方）：`X 0..1.65, Y -18.80..-16.60, Z -3.45..-2.85`，前缘 45° 倒棱 + 中央浅凹槽 | `box` + `polytope_from_planes` | `M_Gunmetal` / `M_LabelGrey` |
| `LDG_guard_bar_01` | L2 | **标志性前端 U 形重工防撞管架**（`Ø0.14 m` 圆角管，弯半径 `1.5D`）：沿 `X = 2.15` 从 `(2.15, -16.50, -4.90)` 前伸到 `(2.15, -18.50, -4.90)` → 45° 斜上至 `(2.15, -19.45, -4.35)` → 横向转折跨到 `(0.0, -19.45, -4.35)`；另加下横杆 `(0.0..2.05, -18.70, -5.15)` 与 2 根竖向连接撑杆 + 管箍 | `tube_path`（拐点圆角）+ `box` 支座 | `M_Gunmetal` / `M_LabelGrey` |
| `LDG_skid_01` | L1 | **双主着陆滑撬导轨**（+X 侧 `X 1.15..1.95`）：重型防滑前着陆脚掌 `Y -18.35..-16.80, Z -6.10..-5.62` + 双平行主滑轨管/箱梁 `Y -17.00..-11.40`（底面从 `-6.05` 微扬至 `-5.82`）+ 3 道横向连接销轴 | `extrude_y` + `polytope_from_planes` + `tube_path` | `M_Gunmetal` / `M_Black` |
| `LDG_struts_01` | L1 | **前后斜撑与后置液压减震连杆**：前 45° 箱形斜撑连 `LDG_skid_01` 与 `LDG_core_01` 前下肩；**后置标志性双斜连杆 + 亮钢液压活塞缸**从滑撬后端 `(1.55, -11.55, -5.85)` 约 45° 斜上接入 `FWD_core_floor` `(1.55, -9.75, -3.25)`，两端带铰耳销轴 | `box` + `tube_path` 液压缸 + 铰耳 | `M_Gunmetal` / `M_LabelGrey` |
| `LDG_belly_rails_01` | L1 | 腹部纵向承力滑轨与系留框架：`X 1.25..1.65` 与 `X 2.60..3.00`，`Y -9.50..+7.00, Z -3.62..-3.28`，每 `2.5 m` 一道横向加强垫块 | `extrude_y` + `box` | `M_Black` / `M_Gunmetal` |

## 3. 自测与验收标准（全过才交付）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B6_ldg_fwd.py ldg_fwd_v1 --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 24000`。
2. `min_z = -6.10 ± 0.05`，`max_z >= -2.90`（含前上台），`min_y = -19.50 ± 0.10`，`max_x <= 3.05`（腹轨）且前架 `Y < -9.6` 严格 `max_x <= 2.30`。
3. 交付 `modules/mod_B6_ldg_fwd.py`、`build/samples/ldg_fwd_v1.blend` 与四视图 `renders/sample/ldg_fwd_v1_{side,top,front,oblique}.png`。
