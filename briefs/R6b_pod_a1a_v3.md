# 派活薄单：R6b · `POD_a1a` v3（打破方盒感：分体前框 + 35° 大切角 + 悬挑顶盖 + 2 级底裙 + 货舱块拉缝）

> 依据：`DECISIONS.md` D040、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` §4.4、§4.5、§6 R6。
> 全部坐标读取 `spec.POD_A1A_V3` 与 `spec.INTERFACES["POD_DUC"]`（Z 一律 `spec.z_of_px` 基准）。

## 1. 写作用域与冻结清单

- **只改**：`modules/mod_B5_pod_duc.py`。
- **冻结**：
  - `DUC_intake_01` 内构叶片与进气口位置不动；
  - 生根面严格维持内侧 **`X = 4.30`（货舱块 `4.275`）** 埋入 `FWD_core_wall`（`X = 4.35`）50–75 mm，严禁外移导致悬空；
  - `POD_mounts_01` 挂点位置不动。
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、读写 `.blend`。

## 2. 改法清单（读取 `spec.POD_A1A_V3`）

| 构件 | 改法 | 建法 |
|---|---|---|
| 前框模块 | 将前端 DUC 竖框外壳（约 `1.60 m` 长）与 `POD_a1a` 主箱独立分开，中间留 **`40 mm` 二级缝** + 竖向护条 | 分体 `extrude_y` + `chamfer_plane` |
| `POD_a1a` 主箱 | **上前角 `35°` 大切角 `0.80 m`**，彻底打破方盒轮廓 | `polytope_from_planes` |
| 主箱侧面 | 侧板整体内嵌 `0.06 m`；**只在中部做 1 条横向压筋带（5 道，深 `0.04 m`）**，不加重复百叶（守 D033 反同质化） | 框体 + 5 道压筋 |
| 独立顶盖 | 顶面改为独立上层盖板**向外悬挑 `0.15 m`**，盖板下方留一级暗缝 | `box` + `chamfer_plane` |
| 底裙 | 下部做 **2 级内收台阶（`0.15 m / 0.25 m`）**，消除底部直楞 | 阶梯 `extrude_y` |
| 货舱块（`POD_waist_blocks_01`） | 保持生根面 `X=4.275` 与总长不变，在 3 个货舱块之间拉开 **`0.15 m` 清晰大暗缝**（内衬深黑连接骨） | 分块 `box` + `chamfer_plane` |

## 3. 自测与验收标准

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B5_pod_duc.py pod_duc_v3 --render
```
数值硬指标：
1. `nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，单侧 `tris <= 24000`。
2. `POD_a1a` 内侧 `min_x <= 4.31`、`POD_waist_blocks_01` `min_x <= 4.28`（生根面不漂移）；`DUC_intake_01` bbox 0 漂移。
3. 交付 `build/samples/pod_duc_v3.blend` 与四视图 `renders/sample/pod_duc_v3_{side,top,front,oblique}.png`。
