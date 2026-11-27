# 派活单：B1 `FWD_wedge` v4（清零 12 处退化面 + D034 `Design.jpg` 顶甲三级缝隙粗细精修）

- **目标文件**：`modules/mod_B1_fwd_wedge.py`（当前已存快照 `modules/versions/fwd_wedge_v3.py`，单侧 11 对象 / 12,588 tris / 非流形 0 / 退化 12）
- **核心依据**：项目根目录新增 3/4 透视主参考图 `Design.jpg`（`DECISIONS.md` D034 与 `docs/BUILD_CONVENTIONS.md` §4f）。`FWD_wedge` v3 主壳、25° 驾驶舱接口与腰部裸露肋架已非常干净，**本单仅聚焦修复 `FWD_armor_plates_01` 的 12 处退化面并将后三段顶甲细化为符合 `Design.jpg` 的非对称三级缝隙粗细语言**。

---

## 一、严格冻结清单（以下 10 个对象一字不动，保持 0 漂移）

- 冻结：`FWD_core_fwd_01`、`FWD_core_mid_01`、`FWD_bow_wedge_01`、`FWD_shoulder_front_01`、`FWD_shoulder_aft_01`、`FWD_deck_mid_01`、`FWD_seam_baffle_01`、`FWD_waist_truss_01`、`FWD_bow_hardware_01`、`FWD_bolts_01`。
- 严禁改动它们的几何、坐标或材质槽（此 10 件已全部 `nonmanifold=0, degenerate=0`）。

---

## 二、本单唯一改动项（重写/精修 `build_armor_plates` → `FWD_armor_plates_01`）

1. **彻底清零 `FWD_armor_plates_01` 的 12 处退化面（硬门禁 `degenerate == 0`）**：
   - 检查 v3 中产生退化面的薄框/尖切角（通常是薄板厚度 < 2.5 × bevel width 或斜切产生微短边），确保所有板/压条厚度 ≥ `0.024 m`，45° 切角边长 ≥ `0.06 m`，构建后执行 `bmesh.ops.dissolve_degenerate(bm, dist=2e-3)` 与 `remove_doubles(dist=1e-3)`，`BEVEL` 宽度与板厚匹配，实测 `degenerate == 0`。
2. **打破后三段顶甲矩形框的重复感，落实 D034 三级缝隙粗细梯队（对照 `Design.jpg`）**：
   - 保留前肩顶面的铰链式检修舱盖（`FWD_shoulder_front_01` 顶面，保持清晰厚重边框与铰链/锁扣）；
   - **替换** `FWD_shoulder_aft_01` 与 `FWD_deck_mid_01` 上原先 3 个高度雷同的大矩形叠框，改为具有明显粗细节奏的非对称重工顶甲分件：
     - **二级主分缝（30–40 mm）**：在顶甲上做错位 L 型 / 45° 折段长贯通暗槽压条（`M_Black` 底衬 + 两侧微阶差 `M_Orange` 装甲压边），打破对称重复；
     - **三级细刻纹与功能小件（8–15 mm）**：
       - 在舰首楔形顶面外侧肩部附近加 **1 组 5 道极窄短排气狭缝**（缝宽 10–12 mm，带微沉台框，`M_Black` 深底，模仿 `Design.jpg` 舰首橙甲上的克制窄短散热槽，绝非大百叶窗）；
       - 在 `shoulder_aft` 顶面外缘加 **1 处齐平嵌入式多边形传感/天线基座盒**（`M_Gunmetal` + `M_LabelGrey` 亮钢细框）；
       - 在 `deck_mid` 靠中轴侧加 **2 条细长低矮加强压筋 / 管线护盖**（高度 25–35 mm，带 45° 端切角与小紧固耳座），**确保 70–75% 的大块橙色顶甲保持干净绷紧的平整折面**。

---

## 三、自检与交付门禁（全项必须通过）

1. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py --out=fwd_wedge_v4 --samples=48 --res=1600x900
   ```
2. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - **`degenerate == 0`**（严禁残留哪怕 1 个退化面）
   - `triangles <= 22000`（镜像前单侧）
   - `bad_material_slots == []`
   - 10 个冻结对象与 v3 零漂移
3. 用 `read_image` 亲自检查 `renders/sample/fwd_wedge_v4_{oblique,top,side}.png`，确认顶甲三级缝隙粗细反差清晰、无重复矩形框、70%+ 大面干净绷紧，然后立即简洁汇报结果并结束会话。
