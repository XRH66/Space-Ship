# 派活薄单：R3 · `SPD_keel` v4b（背脊三维 S 弯管束 + 尾槽 C0/C1/C2 + 爬坡 11 根 Ø0.10 散热细管）

> 依据：`DECISIONS.md` D040（第 4 项）、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §4.1、§6 R3。
> 全部坐标读取 `spec.SPD_KEEL_V4["pipes"]` 与 `spec.SPD_KEEL_V4["rad_bay"]`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与本轮边界

- **只改**：`modules/mod_B1_spd_keel.py`（在 R1 `v4a` 18 件冻结本体上增量添加管线、散热细管与管箍支座；顺手将 Z1 前掠尖角前端收至 `Y >= -10.20` 避免越过 `y_front`）。
- **冻结**：`v4a` 全部 Z1–Z6 本体、圆环、桥盖、护轨、管台、尾框外廓不动；禁止改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`。

## 2. 构件清单与建法（全部读 `spec.SPD_KEEL_V4`）

| 构件名 | 层 | 坐标 / 尺寸 | 建法 | 材质 |
|---|---|---|---|---|
| `SPD_rad_tubes_01` | L2 | 位于 Z3 `16.3°` 主坡散热槽（`Y 0.90..3.00, X 0..0.95`）：镜像后共 **11 根纵向细管**（+X 侧中心 1 根在 `X=0` + 5 根间距 `0.165 m`，`Ø0.10`），管轴严格平行 `16.3°` 主坡；两端各 1 道横集管 `Ø0.20`；中段 `Y=1.95` 1 道压条管卡 | `tube_path` / `revolve_z` + `box` 压条 | `M_LabelGrey` / `M_Gunmetal` |
| `SPD_S1_01` | L2 | 主背脊管 `Ø0.36`，三维 S 弯路径 `spec.SPD_KEEL_V4["pipes"]["S1"]["pts_xyz"]`：`(2.55,-5.50,5.49)→(2.55,-1.20,5.49)→(3.55,-0.30,5.14)→(3.55,5.20,5.14)→(2.55,6.00,5.64)→(2.55,16.50,5.64)`，**弯半径 `R = 0.54 m (1.5D)`**（禁止直角斜接）；3 段变径法兰；7 组 U 形管箍 + 贴面支座（管台段坐 `SPD_ledge`，外折段坐 R2 新甲板顶面） | 圆角折线 `tube_path`（每拐点插 5 段圆弧）+ 圆柱法兰 + `box` 支座 | `M_Gunmetal` / `M_LabelGrey` |
| `SPD_S2_01` | L2 | 次管 `Ø0.18`，`pts_xyz`: `(2.95,-5.50,4.99)→(2.95,4.60,4.99)→(2.80,4.95,5.18)` 汇入 `SPD_wye_seat`，弯半径 `0.27 m (1.5D)`，5 组卡箍支座 | 圆角折线 `tube_path` + `box` 支座 | `M_Gunmetal` |
| `SPD_S3_01` | L2 | 前段 `Ø0.20` `(3.35,-5.50,5.00)→(3.35,-1.00,5.00)` + 后段 `Ø0.20` `(2.95,7.00,5.19)→(2.95,15.80,5.19)` 坐 `SPD_ledge_low`，各 3–4 组卡箍支座 | `tube_path` + `box` 支座 | `M_LabelGrey` |
| `SPD_C0_C1_C2_01` | L2 | Z5 开口尾槽内：**C0** 中轴 `X=0, Y 11.80..16.50, Z 5.85, Ø0.42` + 4 法兰（`OD 0.57, 厚 0.06`）；**C1** `X=0.52, Y 11.80..14.30, Z 5.85, Ø0.34` + `Y=14.20` 横向管箍桥；**C2** `Y 14.30` 起 45° 外扩至 `X=0.78` 到 `16.50`, `Ø0.24`, `R=0.36 (1.5D)` + 变径法兰 | `tube_path` + 法兰环 + `box` 管箍桥 | `M_Gunmetal` / `M_LabelGrey` |

## 3. 自测与验收标准（全过才交付）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_spd_keel.py spd_keel_v4b --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 32000`。
2. S1/S2/S3 所有管件内缘严格在脊柱外墙以外，无穿墙；弯半径 `>= 1.5D`；管箍支座底面与管台 / R2 新甲板接触距离 `< 5 mm`。
3. 散热槽 11 根纵向细管（+X 半侧 1 居中半管 + 5 整管）严格平行 `16.3°` 主坡、不冒出坡顶。
4. 交付 `build/samples/spd_keel_v4b.blend` 与四视图 `renders/sample/spd_keel_v4b_{side,top,front,oblique}.png`。
