# -*- coding: utf-8 -*-
"""B1 ENG_housing —— 尾部对称主引擎舱总成 v2（v1 主体冻结 + L2.5 第一遍细节）

对象清单（12 件，全部 +X 右舷独立引擎组）：
  1 ENG_upper_fwd_01   上倾深灰引擎进气前舱（14° 前倾进气面 + 0.90 m 深凹进气口）
  2 ENG_upper_aft_01   后部橙色上引擎罩（顶部散热格栅 0.40 m 深凹槽 + 后上 45° 收口）
  3 ENG_main_pod_01    外侧深灰主推进舱 A1.A（外侧横向散热凹带 + 前端 45° 迎流切角）
  4 ENG_aft_block_01   尾部喷口收口方舱（1.15 m 深凹喷口腔 + 后外立棱 45° 切角）
  5 ENG_pylon_01       承力挂架与结构桥接箱（前下 0.90 / 后下 0.70 双 45° 切角）
  6 ENG_seam_collar_01 两大主缝内衬 + 侧凹带 / 喷口腔深黑背板（不挂倒角）
  7 ENG_liner_01       进气口深黑内衬背板（独立件，挂 tiny 倒角）
  --- v2 增量（L2.5 第一遍细节；v1 七件外廓一字不动，D018 冻结）---
  8 ENG_intake_vanes_01 进气口内 4 道横向导流叶 + 亮钢前缘条
  9 ENG_top_grille_01   上罩格栅槽 12 道横向散热叶 + 2 道纵向亮钢压条 + 深黑底
 10 ENG_pod_louvers_01   A1.A 侧凹带 6 道水平长鳍 + 3 道竖向亮钢隔肋
 11 ENG_nozzle_frame_01  喷口腔内 3 道周向加强环框（最外一道亮钢唇框）
 12 ENG_upper_panels_01  上舱外侧面 2 块 45° 切角嵌入式叠板 + 深黑内凹散热窗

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
L25 = spec.ENG_HOUSING_L25
BT = spec.BEVEL_TIERS
GU, BK, OR, LG = kit.GU, kit.BK, kit.OR, kit.LG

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


# ---------------------------------------------------------------- 8. 进气口导流叶
def _intake_face_y(z):
    """上舱前倾进气面在给定 z 处的 Y（14° 斜面的解析式，用于叶片前缘退让）。"""
    dz = E["up_z1"] - E["up_z0"]
    return E["up_y_front"] + (E["up_z1"] - z) / dz * E["up_front_tilt_dy"]


def build_intake_vanes(col):
    # 进气口内 4 道横向导流叶 | 把 0.90 m 深腔沿 Z 分层、压平进气流 | 两端插入腔侧壁 10 mm 固定 |
    # 前缘逐叶按 14° 前倾面线性退后 0.15 m，保证任何一片都不伸出前倾面
    ic = E["up_intake_cut"]
    n = L25["intake_vane_n"]
    t = L25["intake_vane_t"]
    ln = L25["intake_vane_len"]
    x0, x1 = ic["x0"] - 0.010, ic["x1"] + 0.010
    sb = kit.SB()
    for i in range(n):
        zc = ic["z0"] + (i + 0.5) * (ic["z1"] - ic["z0"]) / n
        yf = _intake_face_y(zc) + 0.15
        # 叶片本体：GU 横向长条，前后缘埋入腔底 / 前缘条
        kit.box(sb, x0, x1, yf + 0.030, yf + ln, zc - t * 0.5, zc + t * 0.5, GU)
        # 亮钢前缘包条：比叶片厚 10 mm，包住前缘形成迎流高光
        kit.box(sb, x0, x1, yf - 0.010, yf + 0.040,
                zc - t * 0.5 - 0.005, zc + t * 0.5 + 0.005, LG)
    ob = kit.finish("ENG_intake_vanes_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, BT["tiny"])
    return ob


# ---------------------------------------------------------------- 9. 顶部散热格栅
def build_top_grille(col):
    # 橙色上罩格栅槽 12 道横向散热叶 + 2 道纵向亮钢压条 + 深黑底板 |
    # 把 0.40 m 深预留槽做成可读的散热窗 | 叶片两端埋入槽壁 10 mm，压条扣在叶片顶
    gb = E["up_grille_bay"]
    x0, x1 = gb["x0"] - 0.010, gb["x1"] + 0.010
    y0, y1 = gb["y0"] - 0.010, gb["y1"] + 0.010
    zf = gb["z_floor"]
    zg0, zg1 = L25["top_grille_z"]
    sb = kit.SB()
    # 深黑底：比槽四周大 10 mm 埋入槽壁，顶面高出槽底 50 mm
    kit.box(sb, x0, x1, y0, y1, zf - 0.010, zf + 0.050, BK)
    # 12 道横向散热叶
    n = L25["top_grille_n"]
    t = L25["top_grille_t"]
    for i in range(n):
        yc = gb["y0"] + (i + 0.5) * (gb["y1"] - gb["y0"]) / n
        kit.box(sb, x0, x1, yc - t * 0.5, yc + t * 0.5, zg0, zg1, GU)
    # 2 道纵向亮钢压条：低于顶面 20 mm，底部嵌入叶片 10 mm
    for xc in L25["top_bar_xs"]:
        kit.box(sb, xc - 0.035, xc + 0.035, y0 - 0.010, y1 + 0.010,
                zg1 - 0.010, zg1 + 0.040, LG)
    ob = kit.finish("ENG_top_grille_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, BT["tiny"])
    return ob


# ---------------------------------------------------------------- 10. A1.A 侧凹带横栅
def _box_x1_face(sb, x0, x1, y0, y1, z0, z1, mat, mat_x1):
    """单箱体，+X 外缘面单独材质（鳍片亮钢高光边），避免两块共面壳拼出内部面。"""
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    sb.face(a[::-1], mat)
    sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(a[i], a[j], b[j], b[i], mat_x1 if i == 1 else mat)


def build_pod_louvers(col):
    # A1.A 中央横向凹带 6 道水平长鳍（+X 外缘亮钢高光边）+ 3 道竖向亮钢隔肋 |
    # 鳍片两端埋入凹带前后壁 10 mm，隔肋压在鳍片外缘上加强 | 让 0.40 m 深凹带成为重工散热窗
    bc = E["pod_band_cut"]
    y0, y1 = bc["y0"] - 0.010, bc["y1"] + 0.010
    n = L25["pod_louver_n"]
    t = L25["pod_louver_t"]
    xa, xb = L25["pod_louver_x"]
    zlo, zhi = bc["z0"] + 0.08, bc["z1"] - 0.08
    sb = kit.SB()
    for i in range(n):
        zc = zlo + (i + 0.5) * (zhi - zlo) / n
        _box_x1_face(sb, xa, xb, y0, y1, zc - t * 0.5, zc + t * 0.5, GU, LG)
    # 3 道竖向加强隔肋（亮钢，包住鳍片外缘，上下超出鳍片形成框）
    rw = L25["pod_rib_w"] * 0.5
    for f in L25["pod_rib_fracs"]:
        yc = bc["y0"] + f * (bc["y1"] - bc["y0"])
        kit.box(sb, 8.44, 8.80, yc - rw, yc + rw,
                bc["z0"] + 0.010, bc["z1"] - 0.010, LG)
    ob = kit.finish("ENG_pod_louvers_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, BT["tiny"])
    return ob


# ---------------------------------------------------------------- 11. 喷口周向加强环
def _rect_ring_y(sb, x0, x1, z0, z1, t, y0, y1, mat):
    """沿 Y 拉伸的四边闭合矩形管：外框贴腔口，向内伸 t，16 个 quad 无内部重叠面。"""
    ix0, ix1, iz0, iz1 = x0 + t, x1 - t, z0 + t, z1 - t
    fo = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    fi = [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)]
    for yy in (y0, y1):
        for k in range(4):
            k2 = (k + 1) % 4
            sb.face([(fo[k][0], yy, fo[k][1]), (fo[k2][0], yy, fo[k2][1]),
                     (fi[k2][0], yy, fi[k2][1]), (fi[k][0], yy, fi[k][1])], mat)
    for k in range(4):
        k2 = (k + 1) % 4
        sb.quad((fo[k][0], y0, fo[k][1]), (fo[k2][0], y0, fo[k2][1]),
                (fo[k2][0], y1, fo[k2][1]), (fo[k][0], y1, fo[k][1]), mat)
        sb.quad((fi[k][0], y0, fi[k][1]), (fi[k2][0], y0, fi[k2][1]),
                (fi[k2][0], y1, fi[k2][1]), (fi[k][0], y1, fi[k][1]), mat)


def build_nozzle_frame(col):
    # 喷口腔内 3 道周向加强环框 | 沿腔深 22.05 / 22.45 / 22.82 分布 | 前两道深灰承力，
    # 最外一道亮钢唇框收口 | 外沿比腔口大 10 mm 埋入腔壁，向内伸 90 mm
    nc = E["aft_nozzle_cut"]
    t = L25["nozzle_ring_t"]
    w = L25["nozzle_ring_w"]
    ys = L25["nozzle_ring_ys"]
    sb = kit.SB()
    for i, yc in enumerate(ys):
        mat = LG if i == len(ys) - 1 else GU
        _rect_ring_y(sb, nc["x0"] - 0.010, nc["x1"] + 0.010,
                     nc["z0"] - 0.010, nc["z1"] + 0.010, w,
                     yc - t * 0.5, yc + t * 0.5, mat)
    ob = kit.finish("ENG_nozzle_frame_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, BT["tiny"])
    return ob


# ---------------------------------------------------------------- 12. 上舱侧壁叠板
def _plate_with_window(sb, y0, y1, z0, z1, ch, wy0, wy1, wz0, wz1, wch, x0, x1, mat):
    """带矩形窗的板：外框与窗框都是 45° 切角八边形，沿 X 拉伸。
    前后端面各用 8 段 quad 环带闭合，顶点一一配对，无三角化歧义、无内部面。"""
    fo = kit.chamfer_rect(y0, y1, z0, z1, ch)
    fi = kit.chamfer_rect(wy0, wy1, wz0, wz1, wch)
    for xx in (x0, x1):
        for k in range(8):
            k2 = (k + 1) % 8
            sb.face([(xx, fo[k][0], fo[k][1]), (xx, fo[k2][0], fo[k2][1]),
                     (xx, fi[k2][0], fi[k2][1]), (xx, fi[k][0], fi[k][1])], mat)
    for k in range(8):
        k2 = (k + 1) % 8
        sb.quad((x0, fo[k][0], fo[k][1]), (x0, fo[k2][0], fo[k2][1]),
                (x1, fo[k2][0], fo[k2][1]), (x1, fo[k][0], fo[k][1]), mat)
        sb.quad((x0, fi[k][0], fi[k][1]), (x0, fi[k2][0], fi[k2][1]),
                (x1, fi[k2][0], fi[k2][1]), (x1, fi[k][0], fi[k][1]), mat)


def build_upper_panels(col):
    # 上舱外侧面 X=6.25 两块 45° 切角嵌入式次级装甲板 | 嵌入壁面 10 mm、外凸 45 mm |
    # 每块中央一处深黑内凹散热窗 + 4 道横向亮钢百叶 | 打破大面积平板，给出装配层次
    sb = kit.SB()
    for (y0, y1, z0, z1, ch, mat_key, has_vent) in L25["upper_side_plates"]:
        mat = OR if mat_key == "OR" else GU
        outer = kit.chamfer_rect(y0, y1, z0, z1, ch)
        if not has_vent:
            kit.prism_x(sb, outer, 6.24, 6.295, mat)
            continue
        wy0, wy1 = y0 + 0.65, y1 - 0.65
        wz0, wz1 = z0 + 0.38, z1 - 0.38
        _plate_with_window(sb, y0, y1, z0, z1, ch,
                            wy0, wy1, wz0, wz1, 0.10, 6.24, 6.295, mat)
        # 深黑窗底：比窗四周大 30 mm 埋进板体，前表面凹入板面 33 mm（30 mm 厚，避免 8 mm 倒角吃穿）
        kit.box(sb, 6.232, 6.262, wy0 - 0.030, wy1 + 0.030, wz0 - 0.030, wz1 + 0.030, BK)
        # 4 道横向亮钢百叶：两端埋进板体，底部嵌入窗底 4 mm
        nv = 4
        for i in range(nv):
            zc = wz0 + (i + 0.5) * (wz1 - wz0) / nv
            kit.box(sb, 6.258, 6.283, wy0 - 0.020, wy1 + 0.020,
                    zc - 0.0225, zc + 0.0225, LG)
    ob = kit.finish("ENG_upper_panels_01", sb, col, bevel=0.0, seal=False)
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
    # ---- v2 L2.5 细节层（v1 七件已冻结，以下只新增，不动既有外廓）----
    made.append(build_intake_vanes(col))
    made.append(build_top_grille(col))
    made.append(build_pod_louvers(col))
    made.append(build_nozzle_frame(col))
    made.append(build_upper_panels(col))
    # 倒角最后统一挂：保证修改器作用在布尔 / 平面切后的最终拓扑上，且不塌陷
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
