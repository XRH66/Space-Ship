# -*- coding: utf-8 -*-
"""B1 ENG_housing —— 尾部对称主引擎舱总成 v1（L1/L2 规整主体壳体）

对象清单（7 件，全部 +X 右舷独立引擎组）：
  1 ENG_upper_fwd_01   上倾深灰引擎进气前舱（14° 前倾进气面 + 0.90 m 深凹进气口）
  2 ENG_upper_aft_01   后部橙色上引擎罩（顶部散热格栅 0.40 m 深凹槽 + 后上 45° 收口）
  3 ENG_main_pod_01    外侧深灰主推进舱 A1.A（外侧横向散热凹带 + 前端 45° 迎流切角）
  4 ENG_aft_block_01   尾部喷口收口方舱（1.15 m 深凹喷口腔 + 后外立棱 45° 切角）
  5 ENG_pylon_01       承力挂架与结构桥接箱（前下 0.90 / 后下 0.70 双 45° 切角）
  6 ENG_seam_collar_01 两大主缝内衬 + 侧凹带 / 喷口腔深黑背板（不挂倒角）
  7 ENG_liner_01       进气口深黑内衬背板（独立件，挂 tiny 倒角）

规范：
  - 只建 +X 右舷，全部顶点严格 x >= 3.55（避让 SPD_keel 外侧颊 X<=3.45），不碰对称面；
    镜像由 tools/build_ship.py 统一生成左右对称 2 组主引擎，本模块严禁 MIRROR 修改器。
  - 坐标 / 尺寸全部取自 spec.ENG_HOUSING；沿 Y 变化一律「恒定截面 + kit.chamfer_plane 平面切」（D023）。
  - 几何原语复用 modules/ship_kit.py（D020–D025 / D032），不重抄基础网格工具。
  - 倒角在全部布尔 / 平面切完成后统一挂，修改器不塌陷（BEVEL + WEIGHTED_NORMAL）。
  - 避让硬红线：min_x >= 3.54（SPD_keel 外侧颊 3.45）、min_y >= 10.40（MID_08 端盖后缘 10.204）。
"""
import json
import math

import bpy
from mathutils import Vector

import spec
from modules import ship_kit as kit

E = spec.ENG_HOUSING
BT = spec.BEVEL_TIERS
GU, BK, OR = kit.GU, kit.BK, kit.OR

HS = E["seam_w"] * 0.5          # 主缝半宽 20 mm：前后段各退一步，缝里见深黑内衬
D45 = 0.70710678                # 45° 平面法向分量
UP_REF_X = 4.9                  # 上舱前倾面基准点 X（平面跨全宽，仅用于定位）

BEVELS = []                     # 收尾统一挂倒角：(ob, width, segments, angle)


# ---------------------------------------------------------------- 公共小工具
def _keep_bevel(ob, w, segments=None, angle_deg=40.0):
    """登记收尾统一挂倒角：所有布尔 / 平面切完成后再挂，修改器留在最终拓扑上不塌陷。"""
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _cut_box(name, col, x0, x1, y0, y1, z0, z1):
    """布尔 cutter 实体：kit.cut 后即删，不进最终资产。"""
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, GU)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 1. 上倾前舱
def build_upper_fwd(col):
    # 上倾深灰引擎进气前舱 | 占 Y 10.43..16.03、X 3.55..6.25、Z 2.75..6.72 |
    # 恒定八角截面沿 Y 拉伸，前部 D023 单斜平面切出约 14° 前倾进气面，再布尔挖深凹进气口
    y0 = E["up_y_front"] - 0.10
    y1 = E["up_y_split"] - HS
    ob = kit.extrude_y("ENG_upper_fwd_01", col, E["up_sec_xz"], y0, y1, GU, bevel=0.0, seal=True)

    # 前倾进气面：过 P_bot(底前) 与 P_top(顶前) 的单一斜平面，法向朝前下，切掉前下多余角
    dz = E["up_z1"] - E["up_z0"]
    dy = E["up_front_tilt_dy"]
    p_bot = (UP_REF_X, E["up_y_front"] + dy, E["up_z0"])
    kit.chamfer_plane(ob, p_bot, Vector((0.0, -dz, -dy)).normalized())

    # 深凹进气口 | 前脸主进气口，为 L3 格栅 / 导流叶片预留 | 深度 0.90 m，槽底由 ENG_liner_01 封黑
    ic = E["up_intake_cut"]
    cut = _cut_box("_CUT_eng_intake", col,
                   ic["x0"], ic["x1"],
                   E["up_y_front"] - 0.20,
                   E["up_y_front"] + dy + ic["depth"],
                   ic["z0"], ic["z1"])
    kit.cut(ob, cut)

    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 2. 后部橙色上罩
def build_upper_aft(col):
    # 后部橙色上引擎罩 | 占 Y 16.07..22.12、X 3.55..6.25、Z 2.75..6.72 |
    # 恒定八角截面沿 Y 拉伸；顶部挖散热格栅预留槽，后上用 45° 平面收口
    y0 = E["up_y_split"] + HS
    y1 = E["up_y_rear"]
    ob = kit.extrude_y("ENG_upper_aft_01", col, E["up_sec_xz"], y0, y1, OR, bevel=0.0, seal=True)

    # 顶部散热格栅预留凹槽 | 深 0.40 m（6.72 - 6.32），供 v2 装鳍片与格栅 | cutter 上界 7.20 高于顶面
    gb = E["up_grille_bay"]
    cut = _cut_box("_CUT_eng_grille", col,
                   gb["x0"], gb["x1"], gb["y0"], gb["y1"], gb["z_floor"], 7.20)
    kit.cut(ob, cut)

    # 后上 45° 收口切角 | 0.65 m，切点 (4.9, up_y_rear - 0.65, up_z1) | 与尾块前上斜面顺接
    kit.chamfer_plane(ob, (UP_REF_X, E["up_y_rear"] - 0.65, E["up_z1"]), Vector((0.0, D45, D45)))

    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 3. 外侧主推进舱
def build_main_pod(col):
    # 外侧深灰主推进舱 A1.A | 占 Y 13.458..20.628、X 6.10..8.82、Z -3.55..3.15 |
    # 恒定八角截面沿 Y 拉伸；前端外棱迎流切角，外侧中部横向散热凹带
    y0 = E["pod_y0"]
    y1 = E["pod_y1"]
    ob = kit.extrude_y("ENG_main_pod_01", col, E["pod_sec_xz"], y0, y1, GU, bevel=0.0, seal=True)

    # 前端外棱 45° 迎流切角 | 0.45 m，切点 (8.37, pod_y0, 0) | 削掉前外侧直角，降低迎流分离
    x_out = max(x for x, z in E["pod_sec_xz"])
    kit.chamfer_plane(ob, (x_out - 0.45, y0, 0.0), Vector((D45, -D45, 0.0)))

    # 外侧中央横向散热凹带 | A1.A 最醒目的中央暗带 | 深 0.40 m（x 8.42 -> 8.82），槽底由 collar 封黑
    bc = E["pod_band_cut"]
    cut = _cut_box("_CUT_eng_pod_band", col,
                   bc["x_in"], x_out + 0.28,
                   bc["y0"], bc["y1"],
                   bc["z0"], bc["z1"])
    kit.cut(ob, cut)

    _keep_bevel(ob, BT["medium"])
    return ob


# ---------------------------------------------------------------- 4. 尾部喷口方舱
def build_aft_block(col):
    # 尾部喷口收口方舱 | 占 Y 20.668..22.890、X 6.10..8.85、Z -3.55..3.35 |
    # 恒定八角截面沿 Y 拉伸；后外立棱削角，尾端挖 1.15 m 深凹喷口腔（B8 装 ENG_nozzle / ENG_core）
    y0 = E["aft_y0"]
    y1 = E["aft_y1"]
    ob = kit.extrude_y("ENG_aft_block_01", col, E["aft_sec_xz"], y0, y1, GU, bevel=0.0, seal=True)

    # 尾端后外立棱 45° 0.35 m | 削掉尾端外侧直角，与 pod 后缘形成连续收口 | 需在喷口 cut 之前做
    x_out = max(x for x, z in E["aft_sec_xz"])
    kit.chamfer_plane(ob, (x_out - 0.35, y1 - 0.35, 0.0), Vector((D45, D45, 0.0)))

    # 尾部深凹喷口腔 | 深 1.15 m（y 22.890 -> 21.740），八角方框内腔 | 底板由 collar 封黑
    nc = E["aft_nozzle_cut"]
    cut = _cut_box("_CUT_eng_nozzle", col,
                   nc["x0"], nc["x1"],
                   y1 - nc["depth"], y1 + 0.10,
                   nc["z0"], nc["z1"])
    kit.cut(ob, cut)

    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 5. 承力挂架
def build_pylon(col):
    # 承力挂架与结构桥接箱 | 占 X 3.55..6.25、Y 13.624..20.463、Z -2.20..2.90 |
    # 上沿 Z=2.90 插入上舱底 0.15 m、右沿 X=6.25 插入主推进舱 0.15 m、左沿 X=3.55 距 SPD_keel 侧颊 0.10 m；
    # 前后下各切 45° 迎流 / 收口斜角，把上舱、主舱与船体主骨架连成一体（零悬空）
    x0, x1 = E["pylon_x0"], E["pylon_x1"]
    y0, y1 = E["pylon_y0"], E["pylon_y1"]
    z0, z1 = E["pylon_z0"], E["pylon_z1"]
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, GU)
    ob = kit.finish("ENG_pylon_01", sb, col, bevel=0.0, seal=True)

    # 前下 45° 迎流斜切 0.90 m | 切点 (y0+0.45, z0+0.45) | 切掉前下直角
    kit.chamfer_plane(ob, (x0, y0 + 0.45, z0 + 0.45), Vector((0.0, -D45, -D45)))
    # 后下 45° 收口 0.70 m | 切点 (y1-0.35, z0+0.35) | 切掉后下直角，尾流不挂涡
    kit.chamfer_plane(ob, (x0, y1 - 0.35, z0 + 0.35), Vector((0.0, D45, -D45)))

    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 6. 主缝内衬与凹腔背板
def build_seam_collar(col):
    # 同一 SB 收集 4 块互不相连的深黑结构：两主缝挡板 + 两处凹腔背板 | 不挂倒角（藏在腔 / 缝里，倒角只烧面数）
    sb = kit.SB()

    # 上舱主缝内衬挡板 | 卡在 up_y_split 40 mm 主缝内 80 mm 深处 | 截面向内缩 80 mm，与前后舱各咬合 5 mm，防透光
    up_in = kit.offset_path(E["up_sec_xz"], -0.08)
    kit.prism_y(sb, kit.dedupe_poly(up_in),
                E["up_y_split"] - HS - 0.005, E["up_y_split"] + HS + 0.005, BK)

    # 外舱 / 尾块连接颈芯 | 填 pod_y1..aft_y0 40 mm 主缝 | 截面向内缩 120 mm，两侧各咬合 5 mm，防透光
    pod_in = kit.offset_path(E["pod_sec_xz"], -0.12)
    kit.prism_y(sb, kit.dedupe_poly(pod_in),
                E["pod_y1"] - 0.005, E["aft_y0"] + 0.005, BK)

    # 侧面横向散热凹带深黑背衬 | 贴 pod_band_cut 槽底 x_in=8.42，朝外凸 5 mm 成为可见暗底 | 比槽四周大 30 mm 埋进实体
    bc = E["pod_band_cut"]
    kit.box(sb, bc["x_in"] - 0.060, bc["x_in"] + 0.005,
            bc["y0"] - 0.030, bc["y1"] + 0.030,
            bc["z0"] - 0.030, bc["z1"] + 0.030, BK)

    # 尾部喷口腔深黑内底板 | 贴腔底 y=aft_y1-depth，朝后凸 5 mm 覆盖整个腔截面 | 比腔口四周大 20 mm 埋进实体
    nc = E["aft_nozzle_cut"]
    y_floor = E["aft_y1"] - nc["depth"]
    kit.box(sb, nc["x0"] - 0.020, nc["x1"] + 0.020,
            y_floor - 0.090, y_floor + 0.005,
            nc["z0"] - 0.020, nc["z1"] + 0.020, BK)

    return kit.finish("ENG_seam_collar_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 7. 进气口内衬
def build_liner(col):
    # 进气口深黑内衬背板 | 盖住 ENG_upper_fwd_01 进气口 0.90 m 深腔的槽底（y=12.385）|
    # 朝前凸入腔内 100 mm 形成可见黑底，四周大 30 mm 埋进实体，从外部只能看到深黑
    ic = E["up_intake_cut"]
    y_floor = E["up_y_front"] + E["up_front_tilt_dy"] + ic["depth"]
    sb = kit.SB()
    kit.box(sb, ic["x0"] - 0.030, ic["x1"] + 0.030,
            y_floor - 0.100, y_floor + 0.020,
            ic["z0"] - 0.030, ic["z1"] + 0.030, BK)
    ob = kit.finish("ENG_liner_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, BT["tiny"])
    return ob


# ---------------------------------------------------------------- 自检
def _report(names):
    """交付前自检：网格缺陷 / 三角面 / 材质槽 / 求值后 AABB / 修改器清单 / MIRROR。"""
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    boxes = {}
    tris = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        tris[ob.name] = sum(max(len(f.vertices) - 2, 0) for f in me.polygons)
        vs = [obe.matrix_world @ v.co for v in me.vertices]
        if vs:
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
        obe.to_mesh_clear()
    lo = [min(b[0][i] for b in boxes.values()) for i in range(3)]
    hi = [max(b[1][i] for b in boxes.values()) for i in range(3)]
    out = dict(a)
    out.update({
        "tris_per_object": tris,
        "min_x": round(lo[0], 5), "max_x": round(hi[0], 5),
        "min_y": round(lo[1], 5), "max_y": round(hi[1], 5),
        "min_z": round(lo[2], 5), "max_z": round(hi[2], 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "mods": {o.name: [m.type for m in o.modifiers] for o in objs},
        "boxes": boxes,
        "spec_z": [round(min(z for x, z in E["pod_sec_xz"]), 4),
                    round(max(z for x, z in E["up_sec_xz"]), 4)],
    })
    print("DSH_ENG_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_upper_fwd(col))
    made.append(build_upper_aft(col))
    made.append(build_main_pod(col))
    made.append(build_aft_block(col))
    made.append(build_pylon(col))
    made.append(build_seam_collar(col))
    made.append(build_liner(col))
    # 倒角最后统一挂：保证修改器作用在布尔 / 平面切后的最终拓扑上，且不塌陷
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
