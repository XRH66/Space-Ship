# 派活薄单：R4 · `FWD_wedge` v7b（`FWD_core` 空心化 + `FWD_aux_pod`「001」+ 补齐前高甲板 27° 边切板）

> 依据：`DECISIONS.md` D040、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §4.2(1)、§6 R4。
> 全部坐标读取 `spec.FWD_CORE_V2`、`spec.AUX_POD`、`spec.FWD_SHELL_V2`、`spec.INTERFACES`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与本轮边界

- **只改**：`modules/mod_B1_fwd_wedge.py`。
- **彻底删除旧实心大黑砖**：删掉旧的实心 `FWD_core_fwd_01` 与 `FWD_core_mid_01`，用下方空心骨架件（芯壁 + 顶部承台 + 腹底板 + L0 八角环框 + 下颌前脸）取代。
- **顺手补 R2 1 处小缺口**：在 `FWD_deck_fwd_01` 冠部 (`X 2.90`) 与平台 (`X 3.60`) 之间补齐 `27°` 边切斜板（仅留 `25 mm` 二级缝，消除顶视长条空槽）。
- **冻结**：`FWD_bow_wedge_01` 驾驶舱口、`FWD_deck_aft_01/02`、`FWD_cheek_01`、`FWD_shell_details_01` 外廓不动；禁止改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`。

## 2. 冻结生根面（严禁悬空）

| 接口 | 冻结面（`spec.INTERFACES`） |
|---|---|
| `POD_a1a` / 货舱块 / `POD_mounts` | 芯壁外面**严格保持 `X = 4.35`**（上述件埋入 `X = 4.275..4.30` 共 `50–75 mm`，不得悬空） |
| `FWD_sensor_01` 两块耳板 | 下颌前脸 **`|X| <= 2.20` 严格保持 `Y = -17.495`**（耳板埋入 `95 mm`，不得后退）；**仅 `|X| > 2.20` 后退**让位给 `FWD_aux_pod` |
| `SPD_keel` 裙底 | 顶部承台顶 `Z = 4.50` 承托脊柱裙底 `4.55` |

## 3. 构件清单与建法（全部读 `spec.FWD_CORE_V2` & `spec.AUX_POD`）

| 构件名 | 层 | 坐标 / 尺寸 | 建法 | 材质 |
|---|---|---|---|---|
| `FWD_core_wall_01` | L1 | 外面 `X = 4.35`，壁厚 `0.25 m`（`X 4.10..4.35`），`Y -17.495..+10.20`，`Z -2.60..+3.95`（`Y < -15.5` 跟随舰首侧切 `(3.55,-17.6)→(4.55,-15.5)`）；外面每 `1.5 m` 一道 `0.18 m` 竖肋（与腰舱工字肋规整合一，去掉冗余实心块） | 分段 `box` + `polytope_from_planes`（薄壁掏空，单体体积 `< 6 m³`） | `M_Gunmetal` |
| `FWD_core_deck_01` | L1 | 顶部承台 `X 0..4.35, Z 3.95..4.50, Y -17.55..+10.20`（拆为 3 段 `Y` 分块，每块实心体积 `< 7 m³`，缝内深黑衬） | `extrude_y` + `chamfer_plane` | `M_Gunmetal` |
| `FWD_core_floor_01` | L1 | 腹底板 `Z -3.30..-2.60, Y -17.495..+10.20`：拆 3 块底板 + 2 道纵向凸筋，外下角 `45°` 斜切 `0.70 m` | `extrude_y` + `chamfer_plane` | `M_Gunmetal` / `M_Black` |
| `FWD_ring_frames_01` | L0 | 内部八角环框：`Y -16.0..+9.0` 间距 `1.50 m`（挑露空带与下颌腔可见区建 ~10 道），截面 `0.20×0.30`，外缘接芯壁内面与承台/底板，内孔形成八角走廊（`X≤3.5, Z -1.6..2.2`） | 闭合多边形框 `extrude_y` | `M_Black` / `M_Gunmetal` |
| `FWD_chin_front_01` | L1 | 下颌前壁：`X 0..2.20` 位于 `Y = -17.495`（`Z -2.60..+1.15`，保住 `FWD_sensor`）；`X 2.20..4.35` 后退至 `Y = -14.65`（与 `FWD_aux_pod` 后端留 `0.15 m` 暗缝） | `box` + `chamfer_plane` | `M_Gunmetal` |
| `FWD_aux_pod_01` | L2 | 前辅助推进舱（爆炸图 05 / `Design.jpg`「001」）：`X 2.20..4.25, Y -18.10..-14.80, Z -2.80..+0.10`，与芯体间 `0.15 m` 暗缝 + 2 个吊座接入芯壁/底板；**前脸开横向百叶槽 `X 3.35..4.15, Z -2.60..0.00`，约 11 片横向百叶、内凹 `0.30 m`**；外侧面做深炭机械凹腔 | `box` + `polytope_from_planes` + 独立百叶槽框架与 11 片斜叶 | `M_Orange` / `M_Gunmetal` / `M_Black` |
| `FWD_deck_fwd_01`（补丁） | L3 | 在 `X 2.90..3.60, Y -17.55..-6.20` 补齐 `27°` 边切橙色斜板，顶边接冠部外缘留 `25 mm` 缝，底边接平台 `X 3.60 (Z≈5.20)` 留 `25 mm` 缝 | `extrude_y` + `polytope_from_planes` | `M_Orange` |

## 4. 自测与验收标准（全过才交付）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v7b --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 32000`。
2. **彻底消灭大实心块**：逐个网格计算闭合体积，**实心体积 `> 8.0 m³` 的独立块数量 == 0**（大块需按真实结构分缝拆分或空心化）。
3. `FWD_core_wall_01` 外面保持 `X = 4.35 ± 0.01`，`FWD_chin_front_01` 在 `|X|<=2.20` 保持 `Y = -17.495 ± 0.01`；与 `POD_a1a` / 货舱块 / `FWD_sensor` 零悬空。
4. `FWD_deck_fwd` 顶视 `X 2.90..3.60` 不再有宽黑空槽；`FWD_aux_pod_01` 正视可见 11 片横向百叶。
5. 交付 `build/samples/fwd_wedge_v7b.blend` 与四视图 `renders/sample/fwd_wedge_v7b_{side,top,front,oblique}.png`。
