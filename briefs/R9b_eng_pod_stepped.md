# 派活薄单：R9b · 精修尾侧 `A1.A` 推进舱双层阶梯外甲 + 独立尾箍暗颈（`modules/mod_B1_eng_housing.py`）

> 依据：老大最新侧视右红框批注，强化尾部 `A1.A` 推进舱的立体错落起伏与尾箍咬合层次。

## 1. 写作用域与冻结

- **只改**：`modules/mod_B1_eng_housing.py` 中的 `ENG_pod_upper_01`、`ENG_pod_lower_01`、`ENG_aft_collar_01` 及其外侧装甲片/暗颈。
- **100% 冻结**：`ENG_upper_fwd/aft_01`（R6a v8 刚过关不动）、`ENG_lower_thruster_01`、全部 3 组喷口（`ENG_upper_nozzle_01` / `ENG_lower_nozzle_01` / `ENG_aft_nozzle_01`）与 `FX_THRUSTER_PLUMES` 挂点、以及 `X >= 3.55` 避让脊柱。
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、其他模块、读写 `.blend`。

## 2. 改法（造型 + 位置微调一起到位）

1. **`ENG_pod_upper_01` & `ENG_pod_lower_01` 改双层阶梯外凸装甲**：
   - 保留现有内层斜肩基体不变，在上下主箱外侧面（`X ≈ 8.75..8.96`）各自增加独立外凸的**二级主装甲块**（外凸 `0.14 m`，纵向 `Y 14.05..20.20`，上下边缘比内基体各内缩 `0.35 m` 露出内层大斜肩，形成清晰的双层阶梯起伏）；
   - 二级装甲块四周做 45° 切角与 `25 mm` 暗缝边，中间夹紧现有深凹横百叶腰槽，层次感直接拉开。
2. **`ENG_aft_collar_01` 拉开独立暗颈并强化高矮阶梯**：
   - 将尾箍前端向后微调至 `Y = 20.80`（与主箱后壁 `Y = 20.55` 拉开 `0.25 m` 清晰深暗颈槽，内部用缩窄 `0.30 m` 的深黑连接颈过渡）；
   - 尾箍顶面略微抬升至 `Z = 3.55`、底面略微加深至 `Z = -3.55`（相对主箱顶 `2.75` / 底 `-3.25` 形成更强烈的重工阶梯包箍轮廓），尾面与 `ENG_aft_nozzle_01` 喷口无缝衔接且零相交。

## 3. 自测与验收

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py eng_housing_v9 --render
```
硬指标：`nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，`tris <= 38000`；`ENG_upper_aft_01` 与全部喷口 bbox 0 漂移；侧视图 `eng_housing_v9_side.png` 清晰呈现上下双层阶梯外甲 + 主箱与加高尾箍之间的深暗颈槽。
