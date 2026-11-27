# 派活单：B1 `ENG_housing` v5（D034 `Design.jpg` 主参考图收口对齐：前端双叠竖向深导流口 + 三级缝隙粗细）

- **目标文件**：`modules/mod_B1_eng_housing.py`（当前已存快照 `modules/versions/eng_housing_v4.py`，单侧 16 对象 / 27,292 tris / 非流形 0 / 退化 0）
- **核心依据**：项目根目录新增 3/4 透视主参考图 `Design.jpg`（已写入 `DECISIONS.md` D034 与 `docs/BUILD_CONVENTIONS.md` §4f）。`ENG_housing` v4 侧面去同质化重工机械结构已很出色，**本单为极小范围精准收口**，仅对齐主参考图的一处前端造型差异并强化三级缝隙粗细对比。

---

## 一、严格冻结清单（以下 15 个对象与构建函数一字不动，保持 0 漂移）

- 冻结：`ENG_upper_fwd_01`、`ENG_upper_aft_01`、`ENG_main_pod_01`、`ENG_aft_block_01`、`ENG_pylon_01`、`ENG_seam_collar_01`、`ENG_liner_01`、`ENG_intake_vanes_01`、`ENG_top_grille_01`、`ENG_pod_louvers_01`、`ENG_nozzle_frame_01`、`ENG_pipes_01`、`ENG_pod_straps_01`、`ENG_upper_mech_01`、`ENG_bolts_01`。
- 严禁改动它们的几何、坐标或材质槽。

---

## 二、本单唯一改动项（替换 `ENG_turbine_drum_01` → `ENG_front_ducts_01`）

对照 `Design.jpg`（3/4 透视主参考图）：尾侧深炭 `A1.A` 主引擎舱（`ENG_main_pod_01`）的前端面（朝 `-Y`，位于 `Y ≈ 13.70`）**不是**凸出的单圆涡轮鼓，而是与舰首 `DUC` 进气口前后呼应的 **上下双叠竖向大倒角深进气/导流口**。

请删除 `build_turbine_drum` / `ENG_turbine_drum_01`，替换为 `build_front_ducts` 产出 **`ENG_front_ducts_01`**（保持总对象数 16）：

1. **上下双叠大倒角深进气口罩（Upper & Lower Stacked Chamfered Shrouds）**：
   - 安装在 `ENG_main_pod_01` 前端面（`Y ≈ 13.70`），向 `-Y` 探出约 `0.55–0.65 m`（前端止于 `Y ≥ 13.00`，不超前与 `08` 端盖干涉），居中于主舱截面 X 范围（`X ∈ [6.35, 8.60]`，左右留边不超出外立面 `X=8.85`）；
   - 上下两只独立大倒角矩形进气罩（例如下口 `Z ∈ [-3.05, -0.55]`、上口 `Z ∈ [-0.15, 2.35]`），**两口之间留出清晰的一级结构深暗间隔（约 0.35–0.40 m，内衬深色连接颈/横向加强筋）**；
   - 每只进气罩外壳用厚实 45° 大切角八边形框（`M_Gunmetal`，壁厚 `0.16–0.20 m`，带厚重前唇倒角与 `BEVEL`），内部挖深至少 `0.45 m` 见纯黑深喉腔底板（`M_Black`）；
   - 喉腔内配置 **3–4 片倾斜导流叶片**（`M_Gunmetal` + 前缘 `M_LabelGrey` 亮钢细唇，厚度 ≥ 35 mm 防倒角退化）及一根竖向中分导流隔板。
2. **三级缝隙粗细反差（D034 §4f）**：
   - **一级缝（150–400 mm）**：上下两只进气罩之间的深暗间隔腔，以及进气罩后法兰与 `ENG_main_pod_01` 前端面之间的阶差暗缝；
   - **二级缝（30–40 mm）**：进气罩外框四周与主舱对接的厚重螺栓法兰环（`M_Gunmetal` / `M_LabelGrey`）；
   - **三级纹（8–14 mm）**：进气罩外侧斜肩与侧颊上的细窄工艺刻槽/微加强压筋与 4 颗沉头螺栓耳座，**克制不堆砌，70% 罩面保持干净绷紧**。

---

## 三、自检与交付门禁（全项必须通过）

1. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py --out=eng_housing_v5 --samples=48 --res=1600x900
   ```
2. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - `degenerate == 0`
   - `triangles <= 30000`（镜像前单侧）
   - `bad_material_slots == []`
   - 15 个冻结对象三角面数与包围盒与 v4 零漂移
3. 用 `read_image` 亲自检查 `renders/sample/eng_housing_v5_{oblique,front,side}.png`，确认前端双叠竖向大倒角深导流口轮廓利落、喉腔深黑有层次、无穿模或退化棱，然后立即简洁汇报结果并结束会话。
