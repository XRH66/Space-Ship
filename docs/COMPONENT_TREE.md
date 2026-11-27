# 构件树（草案 v1，待检查点 A 过目）

> 依据 `blender-reference-modeling` skill 的拆件原则：真实构造 > 材质分缝 > 重复 > 对称 > 规律性。
> **来源标注**：`ref` = 参考图可辨；`rule` = 按工业规制自创（分缝、螺栓、法兰、管线这类看不清但必须有）；`aesthetic` = 审美决定的构成。
> 每个节点最终要在 `gate/ident.json` 里答完八问才算过关，本文件是给人看的骨架。

## 总览

```
root  ASSEMBLY 整件星舰
├─ FWD  舰首总成
├─ CPK  驾驶舱总成
├─ SPD  中轴脊柱总成
├─ MID  中段主侧甲总成
├─ POD  外挂舱总成
├─ TRS  悬挑护盾与桁架总成
├─ DUC  双层涵道总成
├─ ENG  尾部推进总成
├─ AUX  副推进与作动总成
└─ MEC  机械微件族
```

全船左右对称（`ref`），只建 +X 侧，镜像由主代理统一做。

## 1. FWD 舰首

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `FWD_wedge` | 舰首主楔形（上下合抱） | part | 1 | L3 | hard | ref |
| `FWD_grid` | 前缘横向格栅条带 | mount | 1 组 | L3 | hard | ref |
| `FWD_jaw` | 下颌铲刃（向下的尖刺） | part | 1 | L3 | hard | ref |
| `FWD_chin` | 前缘下唇收口板 | part | 1 | L2 | hard | ref |
| `FWD_sensor` | 前部传感舱组（3-5 个错位小方块） | mount | 1 组 | L3 | hard | ref |

## 2. CPK 驾驶舱

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `CPK_frame` | 斜窗框（立梃 + 横梁 + 角接） | part | 1 | L3 | hard | ref |
| `CPK_glass` | 镀膜玻璃面（与框共形） | mount | 1 | L2 | curved | ref |
| `CPK_brow` | 前伸顶檐（遮光罩） | part | 1 | L3 | hard | ref |
| `CPK_seat` | 舰桥座椅 | mount | 2 | L2 | mixed | rule |
| `CPK_console` | 全息仪表台（自发光面） | mount | 1 | L2 | hard | rule |

> 座椅与仪表台：参考图只透出模糊轮廓，具体造型按舰桥规制自创（`rule`），材质阶段靠 `M_Emissive_Core` 出光。

## 3. SPD 中轴脊柱

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `SPD_keel` | 主龙骨长条（贯穿背部） | **support** | 1 | L3 | hard | ref |
| `SPD_pipe` | 纵向管束 + 卡箍（沿龙骨走） | mount | 1 组 | L3 | hard | rule |
| `SPD_ring` | 顶部环形舱口（俯视中央大圆） | mount | 1 | L3 | hard | ref |
| `SPD_dome` | 环形舱口内的雷达基座 | mount | 1 | L2 | mixed | ref+rule |
| `SPD_channel` | 龙骨两侧的纵向暗槽 | detail | 2 | L3 | hard | ref |

> `SPD_keel` 是 **support**：中段大量构件坐在它上面，它的形从侧视剪影拟合，其余件的高程用射线取自它。

## 4. MID 中段主侧甲

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `MID_plate` | 主侧甲大板（含弯曲收分） | part | 4 | L3 | hard | ref |
| `MID_seam` | 装甲分缝网络（真实几何留缝 3.5cm） | detail | 1 组 | L3 | hard | rule |
| `MID_hatch` | 检修盖（带四角螺栓） | mount | 3 | L3 | hard | ref+rule |
| `MID_lock` | 内凹锁孔 / 快拆座 | mount | 2 | L3 | hard | rule |
| `MID_stripe` | `>>>>>>` 警示斜纹板 | mount | 1 | L2 | hard | ref |
| `MID_number` | `08` 编号板 | mount | 1 | L2 | hard | ref |

> 分缝与螺栓是 `rule`：参考图上能看出有缝，但缝宽与排布按 48m 船的规制推（3.5cm / 24cm 间距）。

## 5. POD 外挂舱

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `POD_A1A` | A1.A 侧舱主体（凸出方筒） | part | 2 | L3 | hard | ref |
| `POD_louver` | 舱面百叶散热窗 | mount | 2 | L3 | hard | ref |
| `POD_lower` | 中段下方外挂舱 | part | 2 | L3 | hard | ref |
| `POD_cradle` | 外挂舱与主体的连接耳座 | mount | 4 | L3 | hard | rule |

## 6. TRS 悬挑护盾与桁架

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `TRS_wing` | 最外侧悬挑护盾翼板 | part | 2 | L3 | hard | ref |
| `TRS_arm` | 跨接支臂（粗杆，**不许糊成实心块**） | part | 6 | L3 | hard | ref |
| `TRS_joint` | 桁架节点（带销轴与法兰） | mount | 6 | L3 | hard | rule |
| `TRS_gap` | 翼板与主体之间的镂空间隙 | — | — | — | — | ref |

> 这一组是全船最容易翻车的地方：参考图上护盾翼是**悬挑**的、靠几根粗臂跨接，中间是镂空。做成连体块即判定不合格。

## 7. DUC 双层涵道

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `DUC_upper` | 上层竖排涵道框 | part | 2 | L3 | hard | ref |
| `DUC_lower` | 下层竖排涵道框 | part | 2 | L3 | hard | ref |
| `DUC_vane` | 导流叶片（阵列 5-7 片） | mount | 2 组 | L3 | hard | rule |
| `DUC_lip` | 进气口唇边（内外双倒角） | mount | 4 | L3 | hard | ref |

> 涵道**开口方向朝前**，从正视图看到那两个深色凹槽；侧视图里它们是中段侧面的竖向切角。

## 8. ENG 尾部推进

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `ENG_housing` | 主引擎舱（深炭灰大方箱） | part | 2 | L3 | hard | ref |
| `ENG_grille` | 散热格栅窗（多层平行片） | mount | 2 | L3 | hard | ref |
| `ENG_nozzle` | 主喷口（矩形带内腔） | mount | 4 | L3 | hard | ref |
| `ENG_core` | 喷口内芯（高温回火渐变） | mount | 4 | L2 | mixed | rule |
| `ENG_upper` | 尾部上侧方舱 | part | 2 | L3 | hard | ref |
| `ENG_lower` | 尾部下侧方舱 | part | 2 | L3 | hard | ref |
| `ENG_strut` | 引擎与主体的连接撑杆 | part | 4 | L3 | hard | ref |

## 9. AUX 副推进

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `AUX_module` | 腹侧倾斜副推进模块 | part | 2 | L3 | hard | ref |
| `AUX_link` | 矢量作动连杆 | mount | 4 | L3 | hard | rule |
| `AUX_gimbal` | 万向座 | mount | 2 | L2 | hard | rule |

## 10. MEC 机械微件族（实例化，不逐个手工建）

| id | 名称 | role | 数量 | 级 | 面型 | 来源 |
|---|---|---|---|---|---|---|
| `MEC_bolt` | 六角螺栓阵列 | detail | 数百 | L3 | hard | rule |
| `MEC_flange` | 双/四管法兰夹 | mount | 12 | L3 | hard | rule |
| `MEC_rail` | 外部抓握扶手杆 | mount | 6 | L3 | hard | ref |
| `MEC_ring` | U 型系留环 | mount | 8 | L3 | hard | rule |
| `MEC_rcs` | RCS 微喷口 | mount | 8 | L3 | hard | rule |
| `MEC_light` | 航行灯座（左红右绿） | mount | 4 | L2 | hard | ref |

> 微件走 `instancing.py` + 几何节点实例化，不做成独立对象堆。

## 统计

| 项 | 数量 |
|---|---|
| 总成 | 10 |
| 节点 | 48 |
| 独立构件族（去对称/去实例） | **约 30** |
| 来源 `ref` | 26 |
| 来源 `rule` | 18 |
| 来源 `aesthetic` / 混合 | 4 |

## 未决歧义（检查点 A 请老大过目）

1. **俯视中央大圆**：侧视图里找不到明确对应。定为「顶部环形舱口 + 雷达基座」，凸起高度 ≤ 舰高 8%。
2. **正视图两侧大凹槽舱**：确认为侧视 `A1.A` 外挂舱的前脸，**同一构件**，不是两件。
3. **尾部推进组数量**：俯视图看像是左右各一大块 + 中间，实际按对称算为 2 组，中央是否有第三组存疑。
4. **舰首下颌尖刺**：侧视图很明显，俯视图看不到对应宽度。按单件薄刃处理。
5. **中段下方外挂舱的深度**：俯视图只能看到投影，深度方向按侧视图腹部轮廓推。
