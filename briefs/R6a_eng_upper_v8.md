# 派活薄单：R6a · `ENG_upper` v8（暗领口 6.77 + V 口 6.49 + 橙罩顶 6.71 + 35° 单切尾）

> 依据：`DECISIONS.md` D040（第 2、3 项）、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §4.3、§6 R6。
> 全部坐标读取 `spec.ENG_UPPER_V8` 与 `spec.INTERFACES["ENG_HOUSING"]`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与冻结清单

- **只改**：`modules/mod_B1_eng_housing.py` 中上引擎舱相关件（`ENG_upper_fwd_01`、`ENG_upper_aft_01`、`ENG_top_grille_01`、`ENG_upper_mech_01`）。
- **100% 冻结（严禁改动坐标与轴线）**：
  - X 型 28° 倾角（D035）；
  - 上/下/尾全部喷口（`ENG_upper_nozzle_01` 轴心 `(4.8907, 21.00, 4.4826)`、`ENG_lower_nozzle_01`、`ENG_aft_nozzle_01`）与 `FX_THRUSTER_PLUMES` 挂点；
  - 外侧分体 `A1.A` 尾舱（`ENG_pod_upper/lower/waist_core`、`ENG_aft_collar`、`ENG_front_ducts`）；
  - 下 X 腿推进器 `ENG_lower_thruster_01`；
  - 脊柱避让 `X >= 3.55`。
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`。

## 2. 改法清单（读取 `spec.ENG_UPPER_V8`）

| 构件 | 改法 | 建法 |
|---|---|---|
| 暗领口（`ENG_upper_fwd_01`） | 不加前领（保持 `Y 10.55..15.35`）；**顶高抬至 `Z = 6.77`**（`Y 10.55..13.95` 平顶），后端改为斜面从 `Y = 13.95 (6.77)` 落到 **`Y = 15.35` 处 V 口底 `Z = 6.49`**（落差 `0.28 m`）；外侧加三角护耳 `0.50×0.60` 带销轴；顶面加作动盒 `0.80×0.50×0.30` | `extrude_y` + `polytope_from_planes` + `box` |
| V 口过渡 | 暗领口后斜面 + 橙罩前倒角（`Y 15.45..16.05` 从 `6.49` 升到 `6.71`）构成真实 V 口，**不做矩形环带** | 平面切 |
| 橙罩（`ENG_upper_aft_01`） | **罩顶抬高至 `Z = 6.71`**（较旧版 `6.55` 抬 `+0.16 m`），平台 `Y 16.05..20.85`；**尾端改单一约 `35°` 切面**从 `Y = 20.85 (6.71)` 切到 `Y = 21.46 (6.27)` 并同步侧面内收 `0.15 m`，自然收拢到冻结的 `ENG_upper_nozzle_01` 喷口环（喷口轴线不动）；八角截面改为**不等倒角**（外上 `0.50` / 内上 `0.20` / 下 `0.30`） | `extrude_y` + `polytope_from_planes` |
| 橙罩外侧护条 | 2 条纵向台阶护条（高 `0.08`、宽 `0.25`，前后起止错开 `0.60 m`） | `box` + `chamfer_plane` |
| 顶面方形格栅（`ENG_top_grille_01`） | 唯一一处方形格栅：`1.20×1.20`，`Y 16.40..17.60`，内凹 `0.12 m`（替换旧长条格栅） | 凹框 + 叶片 |

## 3. 自测与验收标准

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py eng_housing_v8 --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 36000`。
2. 暗领口最高顶 `6.77 ± 0.02`、V 口底 `6.49 ± 0.03`、橙罩平台顶 `6.71 ± 0.02`、尾切末端 `Y≈21.46, Z≈6.27`；`ENG_upper_nozzle_01` bbox 0 漂移；全件 `min_x >= 3.55`。
3. 交付 `build/samples/eng_housing_v8.blend` 与四视图 `renders/sample/eng_housing_v8_{side,top,front,oblique}.png`。
