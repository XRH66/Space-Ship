# 派活单：B5 前外挂 `A1.A` 橙舱 + `DUC` + 腰部 3 货舱块 v2（L3 精细化 + 收拢顶部吊耳）

- **目标文件**：`modules/mod_B5_pod_duc.py`（已存快照 `modules/versions/pod_duc_v1.py`，当前 6 对象 / 8,740 tris / 非流形 0 / 退化 0）
- **核心依据**：`Design.jpg` 主参考图 + `docs/OVERNIGHT_PLAN_20261127.md` 阶段 B2 + `ship_assembly_v7_oblique.png` 实拍检视。

---

## 一、主控看图实测需修 1 处 + L3 细节深化清单（对标 08 白模精细度）

### 1. 必修：`POD_mounts_01` 顶部吊耳内收（消除外肩探出感）
- 在 `ship_assembly_v7_oblique.png` 中，`POD_mounts_01` 的几个三角吊耳在外侧 `X > 6.0` 处高出 `POD_a1a_shell_01` 顶面显得略突兀；
- **修正**：将 `POD_mounts_01` 全部内收至 **`X ∈ [4.30, 5.75]`**、顶高 **`Z ≤ 3.15`**（藏于肩梁悬挑暗腔内，既牢牢连接 `FWD_core_fwd_01` 与肩梁底面、无悬空，又让 `POD_a1a_shell_01` 顶部外肩与 `Design.jpg` 一样干净利落！）。

### 2. `POD_a1a_details_01`（前 `A1.A` 橙舱 L3 深化，严守 D034 三级缝隙 + 75% 干净面）
- 保留现有的前厚肩领与主侧橙甲大形、以及中下部细密横向压筋带；
- 新增：
  - **三级细工艺刻槽（10–14 mm）**：围绕上部 `A1.A` 留白区做 1 条克制的 L 型/45° 折段暗细缝，拉出与二级主分缝（35 mm）的粗细反差；
  - **2 处齐平嵌入式角部快拆锁扣/小检修盖**（`M_Gunmetal` 沉台 + `M_LabelGrey` 提手/锁栓，位于后上角与前下角）；
  - **顶部齐平维护舱口盖 + 底部防撞裙边系留环**（厚度 ≥ 25 mm，全棱倒角）。

### 3. `DUC_intake_01`（双层竖排进气口 L3 深化）
- 在上下两只大倒角进气口罩外框增加 **一圈带沉头螺栓的厚重外接法兰压环**（`M_Gunmetal` + `M_LabelGrey`）、外唇侧颊加强筋与喉腔内中分导流隔板前缘亮钢耐磨条。

### 4. `POD_waist_blocks_01`（腰部 3 块深炭货舱块 L3 深化）
- 保持 3 块厚重深炭八角货舱块及 300 mm 宽一级结构暗隙；
- 为每块新增：**顶部重工吊装耳座、外立面下沿嵌入式拉手槽与角部防撞护块**（严禁贴百叶窗！），并在 3 块之间的 300 mm 深暗隙内穿接 **2 根横向重工液压跨接管 + 管箍**，大幅提升腰部机械真实度。

---

## 二、自检与交付门禁（全项必须实测通过）

1. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B5_pod_duc.py --out=pod_duc_v2 --samples=48 --res=1600x900
   ```
2. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - `degenerate == 0`
   - `triangles <= 26000`（单侧镜像前）
   - `bad_material_slots == []`
   - `min_x >= 4.20, max_x <= 7.75, min_y >= -16.75, max_y <= -4.40`
   - `POD_mounts_01` 顶高 `max_z <= 3.18` 且 `max_x <= 5.85`
3. 用 `read_image` 检查 `renders/sample/pod_duc_v2_{oblique,side,front}.png`，确认吊耳内收干净、三级缝隙粗细反差明确、货舱块跨接管线与 `DUC` 进气唇口精致无穿模，然后简洁汇报结果并结束会话。
