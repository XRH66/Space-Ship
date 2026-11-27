# 08 中段侧甲模块 · v13f 定版说明（白模封版 / 材质起点）

> 形成：2026-11-26 23:31（America/Los_Angeles）　作者：Claude（主控）
> 状态：**老大认可（2026-11-26 23:3x「可以，就这个！很棒！」）**，白模封版，转入材质。
> 决策链：`DECISIONS.md` D014–D026；本文件只讲「v13f 是什么、怎么复现、还欠什么、材质从哪接」。

---

## 1. 文件

| 用途 | 路径 |
|---|---|
| 模块代码（= 快照） | `modules/mod_B0_mid08.py` ≡ `modules/versions/mid08_v13f.py`（逐字节相同） |
| 样件 | `build/samples/mid08_v13f.blend`（49 网格 / 51 对象 / 13398 tris / 非流形 0 / 6 材质） |
| 阶段快照（白模封版） | `build/epochs/mid08_epoch1_clay_done.blend`（v13f 副本，无头重开已验：同上数字） |
| GUI 送显副本 | `build/gui/view_mid08_v13f.blend` |
| 最后一单 / 汇报原文 | `briefs/B0_mid08_v13f.md` / `build/ds_v13f_result.json` |
| 校验脚本 | `tools/checks_mid08_v13f.py`（依赖 `modules/versions/mid08_v13e.py` 与 `_probe/side_fixed_mid08_v13{e,f}.png`） |
| 出图 | `renders/sample/mid08_v13f_{side,top,front,oblique,close,section,compare,overlay,diff,close_neck30,close_neck_cmp}.png` |
| 可回退点 | v13c（老大定标准）、v12（新架构首版）：`modules/versions/mid08_v13c.py`、`mid08_v12.py`，样件同名 |

**复现**：
```
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B0_mid08.py mid08_v13f
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/checks_mid08_v13f.py
python tools/gui_open.py build/samples/mid08_v13f.blend
```
checks 依赖的 `_probe/side_fixed_*.png` 由 `tools/diff_mid08_v11.py` 生成（第 71 行；先跑 `blender.exe -b --factory-startup --python tools/diff_mid08_v11.py -- mid08_v13e mid08_v13f`）。全部工具索引见 `tools/README.md`。

---

## 2. 构造（D020 架构；铺开到其他构件时照抄）

- **截面** `Section`：+X 半边、沿 Y 恒定的 C 形薄壳（外立面 + 上 / 下斜面 + 内翻唇口，朝船体敞开），折点 z 吸附肩缝 `shoulder_z`（y535）与 band 缝 `lower_z`（y610）。方法 `offset / at / z_to_u / band / path_of / facet_at`；`path_of` 截断用 `clip_path_z`（D025）
- **截面件** = Section 派生多边形 × `prism_y`；外板、内衬、肋、端框都由 `offset` 派生
- **面上件**：`place_on(facet, y, z, depth)` / `surface_patch(facets, y0, y1, z0, z1, d0, d1)`；端盖件 raycast 到 `MID_cap_01`（D022）
- **裁切**：`clip_to_silhouette`（侧视 `outline_px` 棱柱）统一裁；切角 `chamfer_plane(co, no)` 删法向正侧
- **沿 Y 变化的外形**：等截面 prism + 平面切，不用逐站缩放 loft（D023）
- **数据表驱动**（spec 里，生成器只读表）：`MID08_DETAILS`（D1–D11）、`MID08_NECK_BLOCKS`（N1–N8）、`MID08_NECK_POSTS`（P1–P2）
- **螺栓**后置：按细节占地 / 切口 / 门洞 / 叠板 keepout（轴心点判定）+ 射线落地自家外板 ≤ 3 mm；预期删除 26 颗（门 12 / 叠板下 12 / 切口 2），留 172 颗
- `build()` 顺序：shell → raise → hatch → ends → liner → ribs → bay → mounts → marks → labels → cap（含颈）→ details → links → fasteners → 统一倒角 / 删裁切体 / 应用修改器 / 清退化 / 重算法线

## 3. 对象与材质（v13f 实测）

| 组 | 对象 | 材质 |
|---|---|---|
| 外板 | `MID_armor_up_01 / mid_01 / shoulder_01 / band_01 / band_02`、`MID_raise_01`、`MID_endframe_front_01 / rear_01`、`MID_cap_01`、`MID_hatch_01`（门板） | M_Orange |
| 切口 / 玻璃 / 深处 | `MID_backplate_01`（band_02 三角切口背板）、`MID_hatch_02`（窗玻璃）、`MID_collar_01`（颈芯墙）、`MID_det_D4 / D10`（小槽） | M_Black |
| 内部结构 | `MID_liner_01`、`MID_frame_int_01`（肋 / 纵梁 / 护条）、`MID_bay_01`、`MID_bay_02`（另含 Black、LabelGrey）、`MID_mount_01`、`MID_link_01` | M_Gunmetal |
| 门窗 | `MID_hatch_03`（锁 / 铰）、`MID_hatch_04`（窗井）、`MID_hatch_05`（窗百叶） | M_Gunmetal |
| 颈 | `MID_neck_blk_N1/N3/N4/N5/N6/N8`、`MID_neck_post_01` | M_Gunmetal |
|  | `MID_neck_blk_N2 / N7`（亮横梁）、`MID_neck_blk_02`（颈螺栓） | M_LabelGrey |
| 标识 | `MID_number_01`（08）、`MID_stripe_01`（V 形警示纹） | M_White |
|  | `MID_cap_02`（端盖竖警示纹） | M_White + M_Gunmetal |
| 细节 | `MID_det_D1/D3/D9` | M_Gunmetal |
|  | `MID_det_D2/D5`（白环 + 环心螺栓） | M_White + M_Gunmetal |
|  | `MID_det_D6/D8`（铭牌） | M_Gunmetal + M_LabelGrey |
|  | `MID_det_D7/D11`（框铭牌） | M_White + M_LabelGrey |
|  | `MID_label_01` | M_Gunmetal + M_LabelGrey |
| 紧固 | `MID_fastener_01`（172 颗） | M_LabelGrey |
| 灯 | `MID_lamp_01` | M_RedLamp（自发光 4.0）+ M_Gunmetal（灯柱） |

材质现由模块内 `MAT_DEF` 定义（`modules/mod_B0_mid08.py` 约 62–72 行，Principled 基色 / 金属度 / 粗糙度）：

| 名 | 基色（线性） | 金属 | 粗糙 |
|---|---|---|---|
| M_Orange | (0.479, 0.117, 0.036) = sRGB (184, 96, 54) | 0.15 | 0.50 |
| M_Gunmetal | (0.058, 0.058, 0.066) | 0.80 | 0.38 |
| M_Black | (0.005, 0.005, 0.006) | 0.00 | 0.90 |
| M_White | (0.780, 0.770, 0.740) | 0.00 | 0.55 |
| M_LabelGrey | (0.440, 0.440, 0.460) | 1.00 | 0.30 |
| M_RedLamp | (0.600, 0.020, 0.012)，自发光 4.0 | 0.00 | 0.40 |

## 4. 材质阶段的接口（交给反重力前要先定的三件事）

1. **槽名两套冲突**：`spec.MATERIAL_SLOTS` / `docs/BUILD_CONVENTIONS.md` §5 是 7 槽（`M_Armor_Orange` …），代码实际 6 名（上表）。建议：**保留 6 名作为材质 ID**（对象已按它分好，改名会动 49 个对象），在材质模块里各自升级为分层节点树；spec 的 7 槽改成映射表
2. **材质放哪**：建议新开 `modules/mat_B0_mid08.py`（只建 / 替换材质节点，不动几何），对 `build/epochs/mid08_epoch1_clay_done.blend` 的副本运行，输出 `mid08_m1`。几何冻结——材质轮任何几何变化都算违规
3. **门禁**：Cycles 必须开 OPTIX（AGENTS.md 环境节）；渲染最多 2 进程、`build/render.lock` 互斥；同机位出 `_compare`（与参考并排）+ 近景；阶段快照 `build/epochs/mid08_epoch2_textured.blend`

## 5. 欠账（几何都已在船内 / 无可见问题，属校验口径或内部件）

| # | 项 | 来源 |
|---|---|---|
| 1 | 颈部件之间穿透深度未按 WELD+0.5 mm 量化（只有 overlap 计数 170） | v13f |
| 2 | N1/N8（斜面块）z 校验选点法错（几何已证在船内） | v13f |
| 3 | `MID_frame_int_01` 与端框 / band_02、D9 与内衬：穿透深度未量化、未按需截短 | v13d/v13e §5.1 |
| 4 | 父子表经 `MID_link_01` 中转的算法没写（bay / mount / lamp 仍报远） | v13d |
| 5 | 端盖包络校验未按逐 px 列重写；叠板下标 2 豁免没写进 checks；08 IoU 判据没接上；窗百叶相交计数未改判 | v13d/v13e |
| 6 | 颈横块 N1–N8 是纯长方体（12 tris），按 BUILD_CONVENTIONS §4b 算未达「小件不裸方块」，材质阶段可接受，铺开前补细节 | 盘点 |
| 7 | ~~side_fixed 生成脚本未固化~~ 已核实就是 `tools/diff_mid08_v11.py`（2026-11-26 23:40） | 盘点 |
| 8 | 快照缺 v5、v9 只有 `_rewrite` | 盘点 |
