# 派活单：B1 `ENG_housing` v7（阶段 B4：尾部全套科幻推进器喷口、矢量喷口瓣、磁约束环与发光能量内核 + L3 细节）

- **目标文件**：`modules/mod_B1_eng_housing.py`（已存快照 `modules/versions/eng_housing_v6.py`，当前 16 对象 / 26,946 tris / 非流形 0 / 退化 0）
- **核心依据**：老大尾视实拍指出尾部喷口不能是实心封死平板 + `docs/OVERNIGHT_PLAN_20261127.md` 阶段 B4（参考《星际公民》Argo/Drake 重工推进器架构）。

---

## 一、严格冻结清单（以下 12 个前/侧面对象保持 0 漂移）

- 冻结：`ENG_upper_fwd_01`、`ENG_upper_mech_01`、`ENG_intake_vanes_01`、`ENG_top_grille_01`、`ENG_pod_upper_01`、`ENG_pod_lower_01`、`ENG_pod_waist_core_01`、`ENG_front_ducts_01`、`ENG_aft_vents_01`、`ENG_pylon_01`、`ENG_pipes_01`、`ENG_seam_collar_01`。
- 严禁改动它们的 X/Y/Z 主位置与 28° X 型倾角。

---

## 二、核心升级：三大推进器尾口彻底告别实心平板（全部右舷 `+X`，`min_x >= 3.45`）

### 1. 上斜置橙色推进器尾口（修改 `ENG_upper_aft_01` 尾端 + 新增 `ENG_upper_nozzle_01`，沿 28° 上外倾轴构建）
- 在 `ENG_upper_aft_01` 后端（`Y ∈ [20.90, 22.10]`）深挖内凹喷腔（深至少 `1.0 m`，内壁 `M_Black` / `M_Gunmetal`），**彻底消除原先平平的橙色实心尾板**；
- 在倾斜局部坐标系 `tilt_up_xz` 内新建 **`ENG_upper_nozzle_01`**，向 `+Y` 探出至 `Y ≈ 22.65`：
  - **8 片交叠重工装甲矢量喷口瓣（Vectoring Iris Petals）**：围绕喷口圆周均匀排布 8 片略向内收拢的厚重深炭金属瓣片（`M_Gunmetal`，厚 ≥ 35 mm，带 45° 倒角），每片外侧配一根细壮亮钢液压作动连杆（`M_LabelGrey`）连向喷口外作动环；
  - **同心磁约束环 + 深部发光等离子核（`M_Emissive_Core`）**：喷腔深处设 2 道同心耐热金属环 + 居中深嵌的发光等离子体环/圆盘（`M_Emissive_Core`，从尾视与斜后视一眼可见科幻能量核心！）。

### 2. 下斜置深炭推进器尾口（升级 `ENG_lower_thruster_01` 后端，沿 28° 下外倾轴构建）
- 在 `ENG_lower_thruster_01` 后端（`Y ∈ [19.60, 20.60]`）**彻底消除平封灰板**，改为深挖 `0.9 m` 的八角/圆形重工钟形喷管（`M_Gunmetal` 厚外环 + `M_Black` 深喉腔），内置 2 道耐热隔热肋环与居中向前微凸的 **能量喷射锥芯（`M_Emissive_Core`）** + 4 道径向导流撑杆（`M_LabelGrey`）。

### 3. 外侧 `A1.A` 高台阶尾箍矩形喷口（升级 `ENG_aft_collar_01` 后端）
- 将尾箍后端矩形喷口腔（`Y ∈ [21.65, 22.90]`）深挖至 **`1.15 m` 深**（彻底消除浅灰平板感）；
- 在喷腔上下缘增设 **2 块厚重 2D 矢量偏转装甲导流板（TVC Paddles，`M_Gunmetal` + 前棱 `M_LabelGrey`）**（略向内微倾 ~12°，类似 F-22 / 重工矩形矢量喷口！）；
- 腔内配 **4 片竖向重工散热导流鳍片**，最深处嵌装 **发光等离子核心格栅（`M_Emissive_Core`）**，让尾视三个主喷口（上圆瓣 + 下钟形 + 外侧矩形 2D 矢量口）形成极具层次的科幻重工推进矩阵！

---

## 三、自检与交付门禁（全项必须实测通过）

1. 控制单侧总三角面数 **`<= 34000`**（允许比 v6 略增以容纳 3 套真实喷口内构，但严禁暴涨，用 12–16 边圆柱与干净倒角保持精炼）。
2. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py --out=eng_housing_v7 --samples=48 --res=1600x900
   ```
3. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - `degenerate == 0`
   - `bad_material_slots == []`
   - `min_x >= 3.45, max_x <= 9.10`
   - 至少 3 处喷口内芯均赋有 `M_Emissive_Core` 材质槽
4. 用 `read_image` 检查 `renders/sample/eng_housing_v7_{oblique,side,front}.png`，并额外确认尾部三大喷口均无实心平封板、矢量喷口瓣与内发光能量芯层次清晰，然后简洁汇报结果并结束会话。
