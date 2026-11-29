# build/textures/ 4K 贴图与投影锚点清单

> 更新：2026-11-29 07:55（America/Los_Angeles）　维护：主控
> 全船 2.5D 表面工程细节与嵌缝微光均采用 **Object-Space 正交投影**（100% 跟随 `PIVOT_*` 旋转不漂移；`MID_08` 左舷镜像法线已按 D049 修正），且全部船体与环境贴图（`32/32`）均已全量 `pack()` 进 `build/epochs/ship_v11_epoch3_final.blend` 与 `build/export/SpaceShip_v11_Saturn_Packed.blend`。

## 通用通道硬契约（D044 / D045 / D047）

| 后缀 | 色彩空间 | 通道定义与中位数门禁 |
|---|---|---|
| `*_relief.png` | `Non-Color` RGB | **R**=高度（`128` 中性，凹缝 `<128`，叠甲 `>128`）；**G**=自遮蔽 AO（`255` 中性，`G_med ≥ 250`）；**B**=外棱冷钢磨损 Curvature（**`0` 中性，`B_med == 0`**） |
| `*_col.png` | `sRGB` RGBA | 相邻大板 ±6–8% 微色差 + 深凹金属槽底；**Alpha 中位数 `< 95`**（严禁全图实心 `255` 覆盖底材与战损） |
| `*_decal.png` | `sRGB` RGBA | 双侧对称工业丝印与警示条（`NO STEP`、`04`、`C-01~03` 等） |
| `*_logo_r.png` | `sRGB` RGBA | 仅右舷（`nx > 0.65`）单侧显示的不对称重工徽标（不镜像） |
| `*_emissive.png` | `sRGB` RGBA | 船体 45° 短槽与嵌缝暖金/微冷自发光遮罩（由 `tools/gen_tex_hull_emissive.py` 生成） |
| `guide_*.png` / `*_preview.png` | `sRGB` RGB | 正交线框锚点底图与叠加自检图（仅校验用，不接入着色器） |

## 5 大全船区域 + `MID_08` 标杆投影表

| 区域前缀 | 投影轴与世界范围（`1 BU = 1 m`） | 分辨率 | 生成脚本 | 挂载材质 |
|---|---|---|---|---|
| `top_fwd_*`（含 `emissive`） | `TOP_XY`: `Y ∈ [-23.0, 8.4]`, `X ∈ [-6.8, 6.8]`（`-X` 在上、`+X` 在下） | `4096×2048` | `tools/gen_tex_top_fwd.py` / `gen_tex_hull_emissive.py` | `M_Orange_FwdTop`（含左舷 `HHL-08` & 右舷 `SEC-08` 单侧 Logo + 嵌缝微光） |
| `top_spd_*`（含 `emissive`） | `TOP_XY`: `Y ∈ [-11.5, 22.0]`, `X ∈ [-4.2, 4.2]` | `4096×1024` | `tools/gen_tex_top_spd.py` / `gen_tex_hull_emissive.py` | `M_Dark_Armor_SpdTop`（含右舷 `CORE-04` 单侧 Logo + 短槽微光） |
| `side_fwd_pod_*`（含 `emissive`） | `SIDE_YZ`: `Y ∈ [-17.5, -5.0]`, `Z ∈ [-3.5, 5.2]` | `4096×2816` | `tools/gen_tex_side_fwd_pod.py` / `gen_tex_hull_emissive.py` | `M_Orange_FwdTop`（翼肩侧壁）+ `M_Orange_POD_A1A` |
| `side_cargo_*` | `SIDE_YZ`: `Y ∈ [-10.0, 1.6]`, `Z ∈ [-4.5, 3.4]` | `4096×2816` | `tools/gen_tex_side_cargo.py` | `M_Cargo_Container`（5 货箱烤漆合金钢 + 冲压肋与角件） |
| `side_eng_*` | `SIDE_YZ`: `Y ∈ [10.2, 23.2]`, `Z ∈ [-3.5, 7.0]` | `4096×3328` | `tools/gen_tex_side_eng.py` | `M_Orange_EngUpper`（含右舷专属 `side_eng_logo_r.png`）+ `M_Dark_Armor_EngSide` + `M_Gunmetal_ENG_A1A` |
| `mid08_*`（8 张） | `SIDE_YZ`: `Y ∈ [-4.25, 10.21]`, `Z ∈ [-3.38, 4.24]` | `4096×2048` | `tools/gen_mid08_maps.py` / `gen_mid08_damage_maps.py` | `MID08_*` 封版标杆材质（D049 双舷镜像法线修复） |
| `ship_{pod,eng}_a1a_decal.png` | 前橙舱 `Y ∈ [-15.95, -9.90]` / 尾暗舱 `Y ∈ [13.70, 20.55]` | `2048×1024` | `modules/mat_ship_core.py` | `M_Orange_POD_A1A` / `M_Gunmetal_ENG_A1A` |

## 360° 3D 环境贴图（`build/textures/env/`，由 `tools/gen_env_textures.py` 生成）

| 文件 | 色彩空间 | 用途与挂接环境 |
|---|---|---|
| `env/env_space_starfield_4k.png` | `sRGB` | 32K 级分层星点 + 18 处星团 + 暗带银河深空天球（`ENV_01_DEEP_SPACE` 世界环境） |
| `env/env_planet_gas_giant_4k.png` | `sRGB` | 卡西尼级土星宏观纬向云带与赤道风暴带底图（与 3D 无限分辨率程序化流体云带叠加） |
| `env/env_planet_rings_2k.png` | `sRGB` | 土星 C / B / A / F 环径向反照率与卡西尼缝/恩克缝透射图（配 4,500 颗 3D 冰粒） |
| `env/env_storm_sky_4k.png` | `sRGB` | 暗夜雷暴云海高空背景天穹（`ENV_02_STORM_CLOUD` 预设） |

> 几何锚点实测数据文件：`build/textures/ship_detail_anchors.json`（由 `tools/export_detail_anchors.py` 从 `v11` 自动导出）。
