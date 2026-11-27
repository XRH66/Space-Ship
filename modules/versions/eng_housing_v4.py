# -*- coding: utf-8 -*-
"""B1 ENG_housing —— 尾部对称主引擎舱总成 v4（D033 反同质化机械重构）

对象清单（16 件，全部 +X 右舷独立引擎组）：
  1 ENG_upper_fwd_01   上倾深灰引擎进气前舱（14° 前倾进气面 + 0.90 m 深凹进气口）
  2 ENG_upper_aft_01   后部橙色上引擎罩（顶部散热格栅 0.40 m 深凹槽 + 后上 45° 收口）
  3 ENG_main_pod_01    外侧深灰主推进舱 A1.A（外侧横向散热凹带 + 前端 45° 迎流切角）
  4 ENG_aft_block_01   尾部喷口收口方舱（1.15 m 深凹喷口腔 + 后外立棱 45° 切角）
  5 ENG_pylon_01       承力挂架与结构桥接箱（前下 0.90 / 后下 0.70 双 45° 切角）
  6 ENG_seam_collar_01 两大主缝内衬 + 侧凹带 / 喷口腔深黑背板（不挂倒角）
  7 ENG_liner_01       进气口深黑内衬背板（独立件，挂 tiny 倒角）
  --- v2 真实功能件（外廓冻结）---
  8 ENG_intake_vanes_01 进气口内 4 道横向导流叶 + 亮钢前缘条
  9 ENG_top_grille_01   上罩格栅槽 12 道横向散热叶 + 2 道纵向亮钢压条 + 深黑底
 10 ENG_pod_louvers_01  A1.A 侧凹带 6 道水平长鳍 + 3 道竖向亮钢隔肋（保留的唯一侧向散热栅）
 11 ENG_nozzle_frame_01 喷口腔内 3 道周向加强环框（最外一道亮钢唇框）
 12 ENG_pipes_01        上舱与主舱之间双管燃油/冷却管束 + 端头接入块/法兰 + 5 组马鞍卡箍
  --- v4 D033 反同质化机械重构（删除 upper_panels / pod_armor / aft_details 侧面百叶）---
 13 ENG_turbine_drum_01 前伸大型圆柱涡轮鼓：主鼓 r=1.55 + 前阶台 + 深黑轴承盖 + 2 道亮钢法兰环 + 6 块径向耳肋
 14 ENG_pod_straps_01   A1.A 两道竖向重工抱箍 + 前上警示条/铭牌 + 后下检修门 + 2 组跨缝液压作动缸
 15 ENG_upper_mech_01   上引擎舱非对称机械护罩：前深灰结构框/斜撑/蓄能罐 + 后橙罩错落护檐/维护槽 + 尾灯/检修盖
 16 ENG_bolts_01        克制的 48 颗结构螺栓（法兰环 / 抱箍座 / 喷口唇框 / 橙罩护檐），不挂倒角

规范：
  - 只建 +X 右舷，全部顶点严格 x >= 3.54（避让 SPD_keel 外侧颊 X<=3.45），不碰对称面；
    镜像由 tools/build_ship.py 统一生成左右对称 2 组主引擎，本模块严禁 MIRROR 修改器。
  - 坐标 / 尺寸全部取自 spec.ENG_HOUSING / L25 / L3；沿 Y 变化一律「恒定截面 + kit.chamfer_plane 平面切」（D023）。
  - 几何原语复用 modules/ship_kit.py（D020–D025 / D032），不重抄基础网格工具。
  - 倒角在全部布尔 / 平面切完成后统一挂，修改器不塌陷（BEVEL + WEIGHTED_NORMAL）。
  - D033：侧面散热栅只保留 A1.A 中央横栅与橙罩顶部格栅两处；其余立面改真实机械结构，不套百叶窗模板。
  - v4 机械件倒角取 tiny / 2 段 / 角限 50°；螺栓阵列不挂倒角。
  - 涡轮鼓法兰环 r=1.62，外缘在 +X 侧削出机加工避让平面，硬守 max_x <= 9.02 包线。
  - 避让硬红线：min_x >= 3.54（SPD_keel 外侧颊 3.45）、min_y >= 10.40（MID_08 端盖后缘 10.204）。
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

import spec
from modules import ship_kit as kit

E = spec.ENG_HOUSING
L25 = spec.ENG_HOUSING_L25
L3 = spec.ENG_HOUSING_L3
BT = spec.BEVEL_TIERS
GU, BK, OR, LG, WH, RL = kit.GU, kit.BK, kit.OR, kit.LG, kit.WH, kit.RL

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


# ---------------------------------------------------------------- 13. 公共辅助：螺栓基座 / 环实体 / 抱箍贴面
def _m_side(x, y, z):
    """朝 +X 的螺栓基座矩阵：局部 Z = 世界 +X，局部 X = +Y，局部 Y = +Z（右手系）。"""
    return Matrix(((0.0, 0.0, 1.0, x),
                   (1.0, 0.0, 0.0, y),
                   (0.0, 1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _m_back(x, y, z):
    """朝 +Y 的螺栓基座矩阵：局部 Z = 世界 +Y，局部 X = 世界 +X，局部 Y = -Z（右手系）。"""
    return Matrix(((1.0, 0.0, 0.0, x),
                   (0.0, 0.0, 1.0, y),
                   (0.0, -1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _m_top(x, y, z):
    """朝 +Z 的螺栓基座矩阵（局部 Z = 世界 +Z）。"""
    m = Matrix.Identity(4)
    m.translation = Vector((x, y, z))
    return m


def _m_front(x, y, z):
    """朝 -Y 的螺栓基座矩阵：局部 Z = 世界 -Y，局部 X = 世界 +X，局部 Y = 世界 +Z。"""
    return Matrix(((1.0, 0.0, 0.0, x),
                   (0.0, 0.0, -1.0, y),
                   (0.0, 1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))

def _ring_solid(sb, outer, inner, mat, axis, a0, a1):
    """闭合环实体：outer / inner 为同点数二维环，沿 axis 从 a0 拉伸到 a1。

    axis="x" 时环点取 (y, z)，axis="z" 时取 (x, y)；2n 个面环 + 4n 个侧壁 quad，无内部面。
    """
    n = len(outer)

    def P(q, a):
        return (a, q[0], q[1]) if axis == "x" else (q[0], q[1], a)

    for k in range(n):
        k2 = (k + 1) % n
        sb.quad(P(outer[k], a0), P(outer[k2], a0),
                P(inner[k2], a0), P(inner[k], a0), mat)
        sb.quad(P(outer[k], a1), P(inner[k], a1),
                P(inner[k2], a1), P(outer[k2], a1), mat)
        sb.quad(P(outer[k2], a0), P(outer[k2], a1),
                P(outer[k], a1), P(outer[k], a0), mat)
        sb.quad(P(inner[k], a0), P(inner[k], a1),
                P(inner[k2], a1), P(inner[k2], a0), mat)


def _pod_face_x():
    """A1.A 主推进舱外侧面 X（spec 八角截面最外点，8.82）。"""
    return max(x for x, z in E["pod_sec_xz"])


# ---------------------------------------------------------------- 14. v3 L3：外露双管束
def build_pipes(col):
    # 上舱与外侧主舱之间外露双管燃油/冷却管束 | 两根纵向主管从 y0 到 y1，
    # 两端由 GU 接入块锁进挂架、LG 法兰环压住管口；5 组 LG 马鞍卡箍座把管子全程扣住
    p = L3["eng_pipes"]
    y0, y1 = p["y0"], p["y1"]
    zb, xin, xout = p["z_base"], p["x_in"], p["x_out"]
    sb = kit.SB()
    # 主管端部各内缩 2 mm，避免与接入块端面共面
    for (xp, zp, r, mk) in p["pipes"]:
        kit.cyl_y(sb, xp, zp, y0 + 0.002, y1 - 0.002, r, 14, GU if mk == "GU" else LG)
    # 两端嵌入挂架的接入块
    for (ya, yb) in ((y0, y0 + 0.14), (y1 - 0.14, y1)):
        kit.box(sb, xin, xout, ya, yb, zb - 0.02, zb + 0.20, GU)
    # 亮钢法兰环：压在管口与接入块交界处
    for (xp, zp, r, mk) in p["pipes"]:
        kit.cyl_y(sb, xp, zp, y0 + 0.14, y0 + 0.18, r + 0.018, 14, LG)
        kit.cyl_y(sb, xp, zp, y1 - 0.18, y1 - 0.14, r + 0.018, 14, LG)
    # 5 组重工马鞍卡箍座
    for yc in p["clamps_y"]:
        kit.box(sb, xin, xout, yc - 0.06, yc + 0.06,
                zb - 0.02, zb + 0.20, LG)
    ob = kit.finish("ENG_pipes_01", sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 15. v4 D033：前伸圆柱涡轮鼓
def _radial_web(sb, cx, cz, r0, r1, ac, w0, w1, y0, y1, mat):
    """绕 Y 轴的径向承力耳肋：内端角宽 w0、外端角宽 w1，沿 Y 拉伸成封闭楔块。"""
    pts = []
    for (rr, hw) in ((r0, w0 * 0.5), (r1, w1 * 0.5)):
        for a in (ac - hw, ac + hw):
            pts.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    kit.prism_y(sb, [pts[0], pts[1], pts[3], pts[2]], y0, y1, mat)


def _flange_ring_y(sb, cx, cz, r_in, r_out, y0, y1, seg, mat, x_max):
    """外缘带 +X 机加工避让平面的法兰环；内缘埋入鼓面 10 mm，前后端面封闭。"""
    outer, inner = [], []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg
        outer.append((min(cx + r_out * math.cos(a), x_max), cz + r_out * math.sin(a)))
        inner.append((cx + r_in * math.cos(a), cz + r_in * math.sin(a)))
    for k in range(seg):
        j = (k + 1) % seg
        sb.quad((outer[k][0], y0, outer[k][1]), (outer[j][0], y0, outer[j][1]),
                (inner[j][0], y0, inner[j][1]), (inner[k][0], y0, inner[k][1]), mat)
        sb.quad((outer[k][0], y1, outer[k][1]), (inner[k][0], y1, inner[k][1]),
                (inner[j][0], y1, inner[j][1]), (outer[j][0], y1, outer[j][1]), mat)
        sb.quad((outer[k][0], y0, outer[k][1]), (outer[k][0], y1, outer[k][1]),
                (outer[j][0], y1, outer[j][1]), (outer[j][0], y0, outer[j][1]), mat)
        sb.quad((inner[k][0], y0, inner[k][1]), (inner[j][0], y0, inner[j][1]),
                (inner[j][0], y1, inner[j][1]), (inner[k][0], y1, inner[k][1]), mat)


def build_turbine_drum(col):
    # 前伸大型圆柱涡轮鼓 | 对标参考图 A1.A 前端圆弧机械鼓 | 轴心 (7.46, -0.10)
    # 主鼓 r=1.55 从 y=12.65 插入主舱前壁 13.55；前阶台 + 深黑轴承盖 + 2 道亮钢法兰环 + 6 块径向耳肋
    # 法兰环 r=1.62，外缘在 +X 侧削出机加工避让平面，硬守 max_x=9.02 包线
    cx, cz = 7.46, -0.10
    sb = kit.SB()
    kit.cyl_y(sb, cx, cz, 12.65, 13.55, 1.55, 24, GU)
    kit.cyl_y(sb, cx, cz, 12.42, 12.68, 1.18, 24, GU)
    kit.cyl_y(sb, cx, cz, 12.36, 12.44, 0.65, 20, BK)
    _flange_ring_y(sb, cx, cz, 1.540, 1.620, 12.735, 12.825, 24, LG, 9.018)
    _flange_ring_y(sb, cx, cz, 1.540, 1.620, 13.255, 13.345, 24, LG, 9.018)
    for k in range(6):
        ac = math.radians(60.0 * k)
        _radial_web(sb, cx, cz, 1.16, 1.530, ac,
                    math.radians(10.0), math.radians(5.0),
                    12.52, 12.665, GU)
    ob = kit.finish("ENG_turbine_drum_01", sb, col, bevel=0.0, seal=True)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 16. v4 D033：竖向重工抱箍 + 液压作动缸
def _strap_profile():
    """A1.A 外侧 C 形抱箍截面：外缘 7 cm 厚，内缘埋入舱壁 2 cm，覆盖外立面与上下 45° 斜肩。"""
    return [
        (8.315, 3.190), (8.890, 2.590), (8.890, -2.990), (8.315, -3.590),
        (8.255, -3.536), (8.800, -2.950), (8.800, 2.550), (8.285, 3.136),
    ]


def _strap_seat(sb, yc, zc):
    """抱箍上下拐角的亮钢张紧座：GU 底座 + 左右 LG 夹爪 + 中央 BK 张紧槽（螺栓另列）。"""
    kit.box(sb, 8.835, 8.930, yc - 0.135, yc + 0.135, zc - 0.150, zc + 0.150, GU)
    for sy in (-1.0, 1.0):
        ya = yc + sy * 0.035
        yb = yc + sy * 0.128
        kit.box(sb, 8.930, 8.975, min(ya, yb), max(ya, yb),
                zc - 0.125, zc + 0.125, LG)
    kit.box(sb, 8.930, 8.966, yc - 0.030, yc + 0.030, zc - 0.110, zc + 0.110, BK)


def _actuator(sb, zc):
    """跨主舱 / 尾块主缝的外露液压作动缸：GU 缸筒 + LG 活塞杆 + 两端铰接耳座。"""
    x = 8.85
    kit.cyl_y(sb, x, zc, 19.85, 20.55, 0.110, 14, GU)
    kit.cyl_y(sb, x, zc, 20.50, 21.15, 0.055, 12, LG)
    kit.cyl_y(sb, x, zc, 20.48, 20.56, 0.128, 14, LG)
    for (ya, yb) in ((19.815, 19.985), (21.020, 21.160)):
        for sx in (8.785, 8.910):
            kit.box(sb, sx - 0.016, sx + 0.016, ya, yb, zc - 0.110, zc + 0.110, GU)
        kit.cyl_x(sb, 0.5 * (ya + yb) + 0.010, zc, 8.760, 8.960, 0.035, 12, LG)
    kit.cyl_x(sb, 21.080, zc, 8.800, 8.905, 0.075, 12, LG)


def build_pod_straps(col):
    # A1.A 竖向重工抱箍 ×2 + 非对称表面语义 + 2 组跨缝液压作动缸 | 挂 tiny 2 段倒角
    # 70% 装甲面保持干净：仅前上警示条 / 铭牌，后下检修门一处
    sb = kit.SB()
    prof = _strap_profile()
    for yc in (14.30, 19.70):
        kit.prism_y(sb, prof, yc - 0.14, yc + 0.14, GU)
        _strap_seat(sb, yc, 2.32)
        _strap_seat(sb, yc, -2.72)
    # 前部上方：4 道竖向白色警示条 + 1 块 LG 铭牌框（打破上下对称）
    for yc in (14.7475, 14.8325, 14.9175, 15.0025):
        kit.box(sb, 8.814, 8.834, yc - 0.0275, yc + 0.0275, 0.99, 1.91, WH)
    kit.box(sb, 8.820, 8.840, 14.75, 15.05, 1.98, 2.10, BK)
    _ring_solid(sb, kit.chamfer_rect(14.75, 15.05, 1.98, 2.10, 0.025),
                kit.chamfer_rect(14.785, 15.015, 2.005, 2.075, 0.012),
                LG, "x", 8.830, 8.850)
    # 后部下方：嵌入式重工检修门（BK 门缝框 + GU 门板 + 门面横筋 + 2 铰链 + LG L 把手）
    kit.box(sb, 8.808, 8.838, 17.37, 19.23, -2.58, -1.12, BK)
    kit.prism_x(sb, kit.chamfer_rect(17.44, 19.16, -2.51, -1.19, 0.12),
                8.830, 8.862, GU)
    kit.box(sb, 8.862, 8.882, 17.55, 19.05, -1.92, -1.82, GU)
    for zc in (-2.36, -1.34):
        kit.box(sb, 8.862, 8.888, 17.425, 17.520, zc - 0.070, zc + 0.070, GU)
        kit.cyl_z(sb, 8.878, 17.455, zc - 0.090, zc + 0.090, 0.022, 8, LG)
    kit.cyl_z(sb, 8.902, 18.980, -2.32, -1.70, 0.024, 8, LG)
    kit.cyl_y(sb, 8.890, -1.72, 18.96, 19.14, 0.024, 8, LG)
    kit.box(sb, 8.862, 8.892, 19.115, 19.155, -1.76, -1.68, LG)
    # 跨 pod_y1..aft_y0 主缝的外露液压作动缸 ×2
    _actuator(sb, 1.95)
    _actuator(sb, -1.95)
    ob = kit.finish("ENG_pod_straps_01", sb, col, bevel=0.0, seal=True)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 17. v4 D033：上舱非对称机械护罩
def _bar_yz(sb, y0, z0, y1, z1, w, x0, x1, mat):
    """YZ 平面内沿两点连线的矩形斜撑（宽 w，X 向厚 x1-x0），两端封口。"""
    dy, dz = y1 - y0, z1 - z0
    ln = math.hypot(dy, dz)
    if ln < 1e-9:
        return
    py, pz = -dz / ln * w * 0.5, dy / ln * w * 0.5
    pts = [(y0 + py, z0 + pz), (y1 + py, z1 + pz),
           (y1 - py, z1 - pz), (y0 - py, z0 - pz)]
    kit.prism_x(sb, pts, x0, x1, mat)


def build_upper_mech(col):
    # 上引擎舱外侧 X=6.25 非对称机械护罩：前深灰舱暴露结构框 + 蓄能罐；后橙罩错落护檐 + 维护槽
    # 同时收编原 ENG_aft_details_01 的尾航行红灯与上前舱顶面检修盖；不设任何百叶窗
    sb = kit.SB()
    # ---- 前深灰上舱：深黑内凹框底 + 上下 GU 护梁 + 2 斜撑 + LG 蓄能圆筒 ----
    kit.box(sb, 6.230, 6.270, 11.72, 15.40, 3.50, 5.70, BK)
    kit.prism_x(sb, kit.chamfer_rect(11.65, 15.45, 5.60, 5.80, 0.060),
                6.24, 6.34, GU)
    kit.prism_x(sb, kit.chamfer_rect(11.72, 15.40, 3.40, 3.60, 0.060),
                6.24, 6.34, GU)
    _bar_yz(sb, 11.95, 3.55, 13.55, 5.62, 0.11, 6.268, 6.325, GU)
    _bar_yz(sb, 15.15, 3.55, 13.62, 5.62, 0.11, 6.268, 6.325, GU)
    kit.cyl_y(sb, 6.32, 4.60, 12.30, 14.80, 0.180, 20, LG)
    for yc in (12.400, 14.700):
        kit.cyl_y(sb, 6.32, 4.60, yc - 0.040, yc + 0.040, 0.205, 20, LG)
        kit.box(sb, 6.270, 6.355, yc - 0.070, yc + 0.070, 4.34, 4.46, GU)
    kit.cyl_y(sb, 6.32, 4.60, 12.24, 12.32, 0.090, 12, BK)
    # ---- 后橙罩：错落前探护檐板 + 檐下承托条 + 深黑维护槽 + 2 液压硬管 + 3 双管卡箍 + 控制阀箱 ----
    kit.prism_x(sb, kit.chamfer_rect(16.95, 21.20, 4.65, 5.85, 0.32),
                6.23, 6.36, OR)
    kit.prism_x(sb, kit.chamfer_rect(16.65, 17.30, 4.80, 5.70, 0.14),
                6.24, 6.395, OR)
    kit.box(sb, 6.26, 6.35, 17.35, 20.95, 4.52, 4.65, GU)
    kit.box(sb, 6.230, 6.270, 17.10, 20.50, 3.45, 4.55, BK)
    kit.prism_x(sb, kit.chamfer_rect(17.05, 20.55, 4.46, 4.60, 0.050),
                6.24, 6.32, GU)
    kit.prism_x(sb, kit.chamfer_rect(17.05, 20.55, 3.40, 3.54, 0.050),
                6.24, 6.32, GU)
    for zc in (3.86, 4.22):
        kit.cyl_y(sb, 6.31, zc, 17.15, 20.45, 0.065, 14, LG)
    for yc in (17.55, 18.85, 20.10):
        for zc in (3.86, 4.22):
            kit.cyl_y(sb, 6.31, zc, yc - 0.030, yc + 0.030, 0.080, 14, LG)
            kit.box(sb, 6.270, 6.345, yc - 0.045, yc + 0.045,
                    zc - 0.075, zc + 0.075, GU)
    _ring_solid(sb, kit.chamfer_rect(18.15, 18.85, 3.58, 4.12, 0.070),
                kit.chamfer_rect(18.24, 18.76, 3.67, 4.03, 0.045),
                GU, "x", 6.300, 6.420)
    kit.box(sb, 6.290, 6.320, 18.20, 18.80, 3.63, 4.07, BK)
    kit.cyl_z(sb, 6.36, 18.50, 4.10, 4.24, 0.028, 10, LG)
    kit.cyl_z(sb, 6.36, 18.50, 4.22, 4.25, 0.085, 14, GU)
    # ---- 尾航行红灯（L3 aft_lamp，保留原角座补平 45° 切角）----
    v = L3["aft_lamp"]
    xw = max(x for x, z in E["aft_sec_xz"])
    cham = xw + E["aft_y1"] - 0.70
    xf_in, xf_out = v["x"] - 0.45, v["x"] + 0.07
    y_rear = v["y"] - 0.008
    y_front = cham - xf_out - 0.028
    kit.prism_z(sb, [(xf_in, y_rear), (xf_out, y_rear), (xf_out, y_front)],
                v["z"] - 0.15, v["z"] + 0.15, GU)
    kit.cyl_y(sb, v["x"], v["z"], v["y"] - 0.012, v["y"] + 0.026, v["r"], 14, GU)
    kit.cyl_y(sb, v["x"], v["z"], v["y"] + 0.022, v["y"] + 0.050,
              v["r"] - 0.014, 14, RL)
    # ---- 上前舱顶面检修盖（L3 upper_hatches）----
    for h in L3["upper_hatches"]:
        chn = h["ch"]
        kit.prism_z(sb, kit.chamfer_rect(h["x0"], h["x1"], h["y0"], h["y1"], chn),
                    h["z0"], h["z1"], GU)
        fx0, fx1 = h["x0"] + 0.10, h["x1"] - 0.10
        fy0, fy1 = h["y0"] + 0.10, h["y1"] - 0.10
        fw = 0.05
        fch = max(chn - 0.05, 0.02)
        _ring_solid(sb,
                    kit.chamfer_rect(fx0, fx1, fy0, fy1, fch),
                    kit.chamfer_rect(fx0 + fw, fx1 - fw, fy0 + fw, fy1 - fw,
                                     max(fch - 0.03, 0.01)),
                    LG, "z", h["z1"] - 0.002, h["z1"] + 0.020)
        hx0 = h["x0"] + 0.30 * (h["x1"] - h["x0"])
        hx1 = h["x1"] - 0.30 * (h["x1"] - h["x0"])
        hy0 = h["y0"] + 0.22 * (h["y1"] - h["y0"])
        kit.box(sb, hx0, hx1, hy0, hy0 + 0.14,
                h["z1"] - 0.022, h["z1"] + 0.002, BK)
    ob = kit.finish("ENG_upper_mech_01", sb, col, bevel=0.0, seal=True)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)

# ---------------------------------------------------------------- 18. v4 D033：克制的结构螺栓
def build_bolts(col):
    # 仅 48 颗：涡轮鼓 2 道法兰环各 12、抱箍张紧座 8、尾喷口外唇框 8、橙罩护檐 8 | 全部 LG，不挂倒角
    sb = kit.SB()
    af, rise = L3["bolt_af"], L3["bolt_rise"]
    # 1. 涡轮鼓法兰环前端面（朝 -Y），半径 1.585，12 颗/环，相位 21° 避开 +X 避让平面
    cx, cz = 7.46, -0.10
    for yf in (12.737, 13.257):
        for k in range(10):
            a = math.radians(18.0 + 36.0 * k)
            x = cx + 1.585 * math.cos(a)
            z = cz + 1.585 * math.sin(a)
            kit.hex_head(sb, _m_front(x, yf, z), af, rise, LG)
    # 2. 两道抱箍上下张紧座（朝 +X，每座 2 颗，夹住中央 BK 槽）
    for yc in (14.30, 19.70):
        for zc in (2.32, -2.72):
            for sy in (-0.075, 0.075):
                kit.hex_head(sb, _m_side(8.973, yc + sy, zc), af, rise, LG)
    # 3. 尾喷口外唇框四角与四边中点（朝 +Y）
    nc = E["aft_nozzle_cut"]
    ox = 0.11
    xa, xb = nc["x0"] - ox, nc["x1"] + ox
    za, zb = nc["z0"] - ox, nc["z1"] + ox
    xm = 0.5 * (nc["x0"] + nc["x1"])
    zm = 0.5 * (nc["z0"] + nc["z1"])
    for (x, z) in ((xa, za), (xb, za), (xa, zb), (xb, zb),
                   (xm, za), (xm, zb), (xa, zm), (xb, zm)):
        kit.hex_head(sb, _m_back(x, 22.888, z), af, rise, LG)
    # 4. 橙罩护檐角部（朝 +X）：主板 4 + 前探鼻板 4
    for (y, z) in ((17.45, 4.98), (17.45, 5.52), (20.75, 4.98), (20.75, 5.52)):
        kit.hex_head(sb, _m_side(6.358, y, z), af, rise, LG)
    for (y, z) in ((16.76, 4.90), (16.76, 5.60), (17.19, 4.90), (17.19, 5.60)):
        kit.hex_head(sb, _m_side(6.393, y, z), af, rise, LG)
    return kit.finish("ENG_bolts_01", sb, col, bevel=0.0, seal=False)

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
    # ---- v2 L2.5 真实功能件（v1 七件已冻结，以下只新增，不动既有外廓）----
    made.append(build_intake_vanes(col))
    made.append(build_top_grille(col))
    made.append(build_pod_louvers(col))
    made.append(build_nozzle_frame(col))
    made.append(build_pipes(col))
    # ---- v4 D033 反同质化机械重构（删除 3 处侧百叶 / 对称切角叠板）----
    made.append(build_turbine_drum(col))
    made.append(build_pod_straps(col))
    made.append(build_upper_mech(col))
    made.append(build_bolts(col))

    # 倒角最后统一挂：保证修改器作用在布尔 / 平面切后的最终拓扑上，且不塌陷
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
