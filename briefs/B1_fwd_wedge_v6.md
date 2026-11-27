# 派活单：B1 `FWD_wedge` v6（阶段 B3：L3 细节收口，对标 08 白模精细度 + D034 三级缝隙粗细）

- **目标文件**：`modules/mod_B1_fwd_wedge.py`（已存快照 `modules/versions/fwd_wedge_v5.py`，当前 11 对象 / 8,678 tris / 非流形 0 / 退化 0，窗台大斜切已按 D037 去除）
- **核心依据**：`Design.jpg` 舰首与中段上橙甲细节 + `docs/OVERNIGHT_PLAN_20261127.md` 阶段 B3 + `docs/BUILD_CONVENTIONS.md` §4e（反同质化）与 §4f（三级缝隙粗细）。

---

## 一、严格冻结清单（以下 9 个主壳与内芯对象一字不动，保持 0 漂移）

- 冻结：`FWD_core_fwd_01`、`FWD_core_mid_01`、`FWD_bow_wedge_01`（含刚修好的直角下窗台）、`FWD_shoulder_front_01`、`FWD_shoulder_aft_01`、`FWD_deck_mid_01`、`FWD_seam_baffle_01`、`FWD_waist_truss_01`、`FWD_bow_hardware_01`。
- 严禁改动它们的轮廓、坐标与材质槽，确保与已封存的 `B2_cockpit` v2（顶檐 `Z=4.78` 双探照灯/护栏、前肩外缘 `Y∈[-15.1,-13.6], X∈[3.45,4.20]` 传感盒、肩下长杆）与 `B5_pod_duc` v2 零干涉！

---

## 二、本单深化项（仅深化 `FWD_armor_plates_01`、`FWD_bolts_01` + 新增 `FWD_shoulder_trim_01`）

目标：将 `FWD_wedge` 顶甲与悬挑肩梁的细节质感从 8.7k tris 提升至 `14,000–18,000 tris` 的 **08 白模标杆级**，同时严格保持 **70–75% 橙色大折面干净绷紧**（绝不贴大面积百叶窗！）：

1. **深化 `FWD_armor_plates_01`（D034 三级缝隙粗细反差）**：
   - 在 `FWD_shoulder_aft_01` 与 `FWD_deck_mid_01` 顶甲的二级 45° 折段主分缝两侧，增设极其克制的 **三级细工艺盖板与沉头快拆锁扣**（厚度 25–30 mm，带 45° 切角与 `M_Gunmetal` 沉台 + `M_LabelGrey` 亮钢扣件，避让 `B2_cockpit` v2 顶灯/护栏 `Y < -13.4` 区域！）；
   - 在 `FWD_deck_mid_01` 中段外肩（`Y ∈ [0.5, 8.5]`）增设 **2 组 5 道极窄短排气狭缝**（缝宽 10–12 mm，呼应 `Design.jpg` 橙肩上的克制微型狭缝阵列）及 1 块齐平嵌入式长条维护盖板；
   - 在 `FWD_bow_wedge_01` 顶檐前中段（避让 `X ∈ [1.05, 2.05], Y ∈ [-20.0, -18.7]` 的探照灯与外缘护栏）增设 2 条细长低矮工艺加强压筋与齐平天线贴片。
2. **新增 `FWD_shoulder_trim_01`（肩梁外棱与下沿暗腔结构件）**：
   - 沿 `FWD_shoulder_aft_01` 与 `FWD_deck_mid_01` 外侧斜颊（`Y ∈ [-10.0, +10.2]`）加装克制的 **齐平系留挂点耳座 × 3**、**微突角标防撞护块 × 3** 与 `08` 前端斜切上方悬挑底面的 **重工承力加强肋条**（`M_Gunmetal`），让侧视与 3/4 视角的橙肩梁更具重工装配纵深。
3. **丰富 `FWD_bolts_01`（规律化沉头紧固件阵列）**：
   - 沿二级主分缝两侧与维护盖板四周布设规整沉头六角螺栓排（`M_LabelGrey`），单颗清晰可辨、不乱撒。

---

## 三、自检与交付门禁（全项必须实测通过）

1. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v6 --samples=48 --res=1600x900
   ```
2. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - `degenerate == 0`
   - `triangles <= 22000`（单侧镜像前）
   - `bad_material_slots == []`
   - `min_x == 0.0`
   - 9 个冻结对象零漂移
3. 用 `read_image` 检查 `renders/sample/fwd_wedge_v6_{oblique,top,side}.png`，确认三级缝隙层次清晰、70%+ 橙甲面干净绷紧、与驾驶舱顶灯/护栏区无重叠，然后简洁汇报结果并结束会话。
