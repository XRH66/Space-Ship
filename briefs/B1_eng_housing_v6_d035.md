# 派活单：B1 `ENG_housing` v6（D035 结构重构：X 型四斜置推进器 + 上下分体夹心 `A1.A` 舱 + 高台阶尾箍）

- **目标文件**：`modules/mod_B1_eng_housing.py`（基于 v4 `modules/versions/eng_housing_v4.py` 重构主体结构，保留 `ship_kit` 工具链与高质量机械细节语言）
- **核心依据**：老大红线纠偏（`DECISIONS.md` **D035**）+ 主参考图 `Design.jpg`（**D034**）+ `spaceship_3view.jpg` 侧视与正视。
- **本单目标**：一次性彻底修正三个根本三维结构错误，并保持 `nonmanifold == 0, degenerate == 0, tris <= 30000`（单侧 `+X`，镜像由 `build_ship.py` 统一完成）。

---

## 一、三大必改结构（严格按老大红线 D035 执行）

### 1. X 型斜置上下推进器（正视可见，绕 Y 轴外倾 `28°`）

在 `FRONT VIEW`（正视，X 向右、Z 向上）中，尾部推进器是**四个呈 X 型交叉斜置的推进器**（右舷 `+X` 建上外倾 1 组 + 下外倾 1 组，镜像后自然形成 X 型四组）：

- **上外侧斜置推进器（`ENG_upper_fwd_01` + `ENG_upper_aft_01` + `ENG_intake_vanes_01` + `ENG_top_grille_01` + `ENG_upper_mech_01`）**：
  - 旋转枢轴 `pivot_up = (4.70, 4.55)`，**顶部向 `+X` 外倾 `tilt = 28°`**（正视从中心向右上斜伸）：
    ```python
    def tilt_up_xz(lx, lz, px=4.70, pz=4.55, deg=28.0):
        t = math.radians(deg)
        return (px + lx * math.cos(t) + lz * math.sin(t),
                pz - lx * math.sin(t) + lz * math.cos(t))
    ```
    （校验：局部顶部 `lz = +1` → `x = px + sin(28°) > px`，顶部朝外 `+X` 倾斜。）
  - 纵向范围保持 `Y ∈ [10.55, 22.10]`：`ENG_upper_fwd_01`（深炭前倾进气领口 `Y ∈ [10.55, 16.00]`，前端下斜衔接脊柱）+ `ENG_upper_aft_01`（台阶橙色后整流罩 `Y ∈ [16.04, 22.10]`），全部截面点通过 `tilt_up_xz` 生成，使整个上推进器真正绕 Y 轴外倾 28°！
  - 在倾斜坐标系内保留前端深喉导流叶片（`ENG_intake_vanes_01`）、橙罩顶部后侧精炼内凹格栅（`ENG_top_grille_01`）及非对称机械外构（斜撑/管路/小切角护板，严禁百叶窗同质化）。

- **新增：下外侧斜置推进器（`ENG_lower_thruster_01`）**：
  - 旋转枢轴 `pivot_lo = (4.65, -3.10)`，**底部向 `+X` 外倾 `tilt = 28°`**（正视从中心向右下斜伸，与上推进器构成完整 X 型交叉）：
    ```python
    def tilt_lo_xz(lx, lz, px=4.65, pz=-3.10, deg=28.0):
        t = math.radians(deg)
        return (px + lx * math.cos(t) - lz * math.sin(t),
                pz + lx * math.sin(t) + lz * math.cos(t))
    ```
    （校验：局部底部 `lz = -1` → `x = px + sin(28°) > px`，底部朝外 `+X` 倾斜。）
  - 纵向范围 `Y ∈ [11.00, 20.60]`：在侧视中位于 `A1.A` 尾舱下方，前端（`Y ≈ 11.00..13.50`）略向下前倾探出（`Z_bot ≈ -4.85`），后段收至 `Z_bot ≈ -4.15`；包含深炭重工八角外壳（`M_Gunmetal`）、前端深凹圆柱/八角推进器内筒（`M_Black` 喉腔 + `M_LabelGrey` 亮钢环唇，在正视底部左右清晰可见）、2 道外部加强抱箍，以及向上斜连 `ENG_pylon_01` 的厚实深炭承力支臂（无悬空）。

### 2. 尾侧 `A1.A` 主舱改「上下分体夹心 + 深凹细肋腰槽 + 高台阶尾箍」（不再是整块大黑盒！）

严格对照老大红框与 `Design.jpg`：
- **`ENG_pod_upper_01`**（上厚装甲块）：`Y ∈ [13.70, 20.55]`，`X ∈ [6.15, 8.85]`，`Z ∈ [0.65, 2.75]`，45° 大切角上下边缘，`M_Gunmetal`，外立面保持 75% 干净绷紧（只加 1 条利落二级分缝 + 极克制三级细刻槽与沉头螺栓）。
- **`ENG_pod_lower_01`**（下厚装甲块，`A1.A` 所在块）：`Y ∈ [13.70, 20.55]`，`X ∈ [6.15, 8.85]`，`Z ∈ [-3.25, -0.75]`，45° 大切角上下边缘，`M_Gunmetal`，外立面大面积干净留白（为 Epoch 2 `A1.A` 标识与细刻线留出整洁平面），仅在下沿加细长防撞棱边与少量紧固件。
- **`ENG_pod_waist_core_01`**（中间向内深凹的水平细肋腰槽）：
  - 位于上下块之间 `Z ∈ [-0.75, +0.65]`、`Y ∈ [13.85, 20.45]`；
  - **外表面相对上下块向船内退缩 `0.50 m`**（退至 `X ≈ 8.35`，制造强烈的一级结构暗影腰沟！）；
  - 深凹槽底衬纯黑 `M_Black`，槽内排布 **6–7 条紧致水平重工散热加强肋**（`M_Gunmetal` + 前棱 `M_LabelGrey`，厚度 ≥ 35 mm 防退化），前后两端由 **2 根粗壮竖向拉紧连接柱/抱箍** 机械锁紧上下两块装甲（真正体现分体夹心装配感）。
- **`ENG_front_ducts_01`**（前端上下双叠竖向大倒角深进气/导流口，对齐 `Design.jpg`）：
  - 安装在主舱前端面 `Y ∈ [13.05, 13.72]`，`X ∈ [6.35, 8.55]`；
  - 上下两只独立大倒角深进气口罩（下口 `Z ∈ [-3.00, -0.70]`、上口 `Z ∈ [-0.25, 2.35]`），两口之间留出清晰暗隙；每只罩内深挖 `0.45 m` 见 `M_Black` 深喉底，内置 3 片倾斜导流叶。
- **`ENG_aft_collar_01`**（高出主体的台阶厚重尾箍，对齐老大红框！）：
  - 位于 `Y ∈ [20.62, 22.90]`，`X ∈ [6.15, 8.88]`；
  - **顶部明显高出上装甲块 `0.65 m`（`Z_top = 3.40` vs 上块 `2.75`）**，底部亦略下探至 `Z_bot = -3.40`，在侧视与 3/4 透视中形成极鲜明的台阶式厚尾箍轮廓！
  - 尾箍外侧面做 **1 组 5 道斜向短排气狭缝**（三级细槽，宽 12–15 mm，倾角 ~30°，对照侧视参考图尾块上的斜线纹！），尾端深挖喷口内腔（`M_Black` + `M_Gunmetal` 喷口导流框）。

### 3. 连接承力架（`ENG_pylon_01` + `ENG_pipes_01`）
- `ENG_pylon_01` 将中轴脊柱外侧（`X ≈ 3.55`）与上斜置推进器、下斜置推进器及外侧分体 `A1.A` 舱三者牢固刚性连接，确保**没有任何悬浮零件**。
- `ENG_pipes_01` 保留主舱与上推进器沟槽间的重工液压管路与卡箍。

---

## 二、自检与交付门禁（必须全部实测通过）

1. 运行无头构建与 5 机位渲染（必须加 `--python-exit-code 1`）：
   ```powershell
   & "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_eng_housing.py --out=eng_housing_v6 --samples=48 --res=1600x900
   ```
2. **硬性拓扑指标**：
   - `nonmanifold == 0`
   - `degenerate == 0`（对所有薄件厚度 ≥ `0.03 m`，用 `dissolve_degenerate(2e-3)` + `remove_doubles(1e-3)` 保护）
   - `triangles <= 30000`（单侧镜像前）
   - `bad_material_slots == []`
   - 所有顶点 `min_x >= 3.40`（不侵入中轴脊柱 `SPD_keel`），`max_x <= 9.10`
3. 用 `read_image` 亲自检查 `renders/sample/eng_housing_v6_{front,side,oblique}.png`：
   - **正视图（`front`）**必须一眼看出上外倾 + 下外倾的 X 型斜置推进器角度！
   - **侧视图（`side`）**必须一眼看出 `A1.A` 舱的上下分体深凹夹心结构 + 高出主体的台阶尾箍 + 下方斜探出的下推进器！
   - 确认无穿模、无悬空、无退化棱后，简洁汇报数据并结束会话。
