# -*- coding: utf-8 -*-
"""B1 SPD_keel v4a —— 分区变宽本体 + 爬坡两平面 + 桥盖 + 护轨 + 尾槽墙

依据：DECISIONS.md D040、WorkLog202611271940 §3.4C/D、§4.1、§6 R1。
全部坐标读 spec.SPD_KEEL_V4；Z 一律 spec 基准。旧等宽 3.10 m 本体与旧侧颊已整体删除重写。

对象（13 主件 + 2 明细件）：
  1  SPD_body_z1       圆环宽基座（X 2.65 / 顶 5.65 / 井 r2.12 井底 5.30 / 前外角 45° 切肩）
  2  SPD_body_z2       腰段（X 2.30 / 顶 5.605 顶板 / 本体 5.43 / 后端接 16.3° 坡）
  3  SPD_body_z3       坡段本体（X 1.95 / 顶 = 坡线-0.30 / 散热槽 0.95x0.30 斜切）
  4  SPD_body_z4       高台本体（X 1.95 / 顶 6.47 / 中央减重槽 6.46）
  5  SPD_body_z5       尾槽墙（槽口 1.13 / 槽底 5.55 / 墙顶 6.10 / 3 道竖肋）
  6  SPD_body_z6       尾端收分（2.10→1.75 / 顶 6.05 / 排热格栅腔）
  7  SPD_baffles       5 道主缝内侧深黑挡板（内缩 60 mm，跨缝 ±40 mm）
  8  SPD_top_plate     Z2–Z4 顶板 0.18 m（外廓内收 0.15 / 同斜平面 / Z1 前端前掠尖角）
  9  SPD_ring          圆环半周（外 2.48 / 井 2.12 / 顶 5.95）+ 井内转环 + 4 锁块
 10  SPD_ring_bridge   桥盖（X 0–2.75 / Y -7.90..-6.70 / 顶 6.27 / 桥下 0.10 暗缝）
 11  SPD_rail          Z3–Z4 护轨（X 1.95–2.25 / 顶 6.77 / 外侧 30° 倒棱）
 12  SPD_ledge         管台（Z2 / Z4 / Z5）+ 低台 + wye_seat
 13  SPD_aft_underframe 尾段承力框（X 0–3.50 / Z 2.50–4.55 / 底槽 + 切角）
 14  SPD_louver_bridge  Z4 斜百叶桥（Y 10.2–11.4，坐在顶板上）
 15  SPD_tail_details   Z6 排热格栅 + U 形 Ø0.10 护杠

规范：
  - 只建 +X 右舷；X=0 由 kit.chamfer_plane 切平封口，模块内无 MIRROR。
  - 主壳禁止圆弧；圆柱面只用于圆环 / 井 / 管 / 护杠。
  - 建法优先 prism_x / prism_y 恒定截面，只有圆井、散热槽、格栅腔三处用布尔；
    平面收分一律 kit.chamfer_plane。
  - 倒角在全部布尔/切角之后统一挂 BEVEL + WEIGHTED_NORMAL；主壳 medium 35 mm，
    顶板/护轨/管台 small 20 mm，圆环 tiny 8 mm。ANGLE 模式按二面角阈值抓折脊，
    小件按 clamp_overlap 自动收窄，不塌陷。
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

import spec
from modules import ship_kit as kit

K4 = spec.SPD_KEEL_V4
Z = K4["zones"]
BT = spec.BEVEL_TIERS
GU, BK, LG, RL = kit.GU, kit.BK, kit.LG, kit.RL

SEAM = float(K4["seam_w"])
HS = SEAM * 0.5
D45 = 0.70710678
CUT_TOP = 7.20
FRONT_SHOULDER = 0.85      # 薄单给定：前外角 45° 切肩，规整取值
RAIL_H = 0.30              # 护轨截面总高 = z_top - 本体顶（露出 rail_rise 0.12）
PLATE_T = float(K4["top_plate_t"])
PLATE_EMBED = 0.005        # 顶板底面压进本体 5 mm，杜绝共面
TK = PLATE_T

R = K4["ramp"]
YF = float(K4["y_front"])
YT = float(K4["y_tail_rear"])
Y_SK = float(K4["z_skirt"])

# 圆环座键沿用 spec.SPD_KEEL（V4 未重复，数值与薄单冻结值一致）
Y_RING_C = round(float(spec.SPD_KEEL["y_ring_c"]), 2)
R_WELL = float(spec.SPD_KEEL["ring_r_well"])
R_RING_OUT = float(spec.SPD_KEEL["ring_r_out"])
Z_WELL = float(spec.SPD_KEEL["z_cradle_well"])
Z_RING_TOP = float(spec.SPD_KEEL["z_cradle_rim"])
RING_SEGS = int(spec.SPD_KEEL["ring_segs"])

BEVELS = []


# ---------------------------------------------------------------- 公共小工具
def _ramp_z(y):
    """16.3° 主坡 + 10.9° 过渡坡的折线高度（H 基准，不含护轨）。"""
    if y <= R["y1"]:
        return R["z0"] + (y - R["y0"]) * (R["z1"] - R["z0"]) / (R["y1"] - R["y0"])
    return R["z1"] + (y - R["y1"]) * (R["z2"] - R["z1"]) / (R["y2"] - R["y1"])


def _slope_planes(off):
    """顶面切平面：坡线向下偏移 off，保留下方。"""
    out = []
    for ya, za, yb, zb in ((R["y0"], R["z0"], R["y1"], R["z1"]),
                           (R["y1"], R["z1"], R["y2"], R["z2"])):
        dy, dz = yb - ya, zb - za
        n = Vector((0.0, -dz, dy)).normalized()
        out.append(((0.0, ya, za - off), tuple(n)))
    return out


def _slope_planes_up(off):
    """底面切平面：坡线向下偏移 off，保留上方。"""
    return [(co, (-n[0], -n[1], -n[2])) for co, n in _slope_planes(off)]


def _seed_box(name, col, x0, x1, y0, y1, z0, z1, mat=GU):
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, mat)
    return kit.finish(name, sb, col, 0.0, False)


def _flat_x0(ob):
    """对称面切平：清掉 x<0 并封口（D023 平面切）。"""
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    return ob


def _bevel(ob, w, seg=2, ang=10.0):
    BEVELS.append((ob, w, seg, ang))
    return ob


def _polar_m4(deg, yc):
    """绕 (0, yc) 的极坐标局部系：局部 X=径向、Y=切向、Z=向上。"""
    th = math.radians(deg)
    u = Vector((math.sin(th), math.cos(th), 0.0))
    v = Vector((-math.cos(th), math.sin(th), 0.0))
    m = Matrix((u, v, Vector((0.0, 0.0, 1.0)))).transposed().to_4x4()
    m.translation = Vector((0.0, yc, 0.0))
    return m


def _half_ring(sb, yc, r_in, r_out, z0, z1, cham, seg, mat):
    """+X 半周矩形截面环：θ 0..π 扫掠，两端 X=0 封口。"""
    prof = [(r_out, z0), (r_out, z1 - cham), (r_out - cham, z1),
            (r_in + cham, z1), (r_in, z1 - cham), (r_in, z0)]
    rings = []
    for i in range(seg + 1):
        th = math.pi * i / seg
        st, ct = math.sin(th), math.cos(th)
        rings.append([(r * st, yc + r * ct, z) for r, z in prof])
    for a, b in zip(rings, rings[1:]):
        for k in range(len(prof)):
            j = (k + 1) % len(prof)
            sb.quad(a[k], a[j], b[j], b[k], mat)
    sb.tri_cap(rings[0], mat, "yz")
    sb.tri_cap(rings[-1], mat, "yz")


def _sweep_tube(sb, path, r, seg, mat, bend=0.18, arc=6):
    """3D 折线圆管扫掠：转角用二次 Bezier 圆角，端点圆盘封口。"""
    P = [Vector(p) for p in path]
    pts = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u1, u2 = b - a, c - b
        l1, l2 = u1.length, u2.length
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        u1.normalize()
        u2.normalize()
        ang = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
        if ang < 1e-3 or bend <= 0.0:
            pts.append(b)
            continue
        t = min(bend * math.tan(ang * 0.5), l1 * 0.45, l2 * 0.45)
        p0, p1 = b - u1 * t, b + u2 * t
        for k in range(1, arc + 1):
            s = k / arc
            pts.append((1.0 - s) ** 2 * p0 + 2.0 * (1.0 - s) * s * b + s * s * p1)
    pts.append(P[-1])
    clean = []
    for p in pts:
        if not clean or (p - clean[-1]).length > 1e-5:
            clean.append(p)
    rings = []
    for i, p in enumerate(clean):
        if i == 0:
            tg = clean[1] - p
        elif i == len(clean) - 1:
            tg = p - clean[-2]
        else:
            tg = clean[i + 1] - clean[i - 1]
        tg.normalize()
        up = Vector((0.0, 0.0, 1.0))
        if abs(tg.dot(up)) > 0.95:
            up = Vector((0.0, 1.0, 0.0))
        n1 = tg.cross(up).normalized()
        n2 = tg.cross(n1).normalized()
        rings.append([tuple(p + n1 * (r * math.cos(2.0 * math.pi * k / seg))
                              + n2 * (r * math.sin(2.0 * math.pi * k / seg)))
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            sb.quad(a[k], a[j], b[j], b[k], mat)
    sb.face(rings[0][::-1], mat)
    sb.face(rings[-1], mat)


# ---------------------------------------------------------------- 派生高度
Z2_TOP = float(Z["Z2"]["z_top"])
Z2_BODY_TOP = Z2_TOP - TK
Z2_PLATE_TOP = Z2_TOP - PLATE_EMBED
Z2_PLATE_BOT = Z2_PLATE_TOP - TK
# 顶板顶线与坡线相交处：5.61-0.125 = ramp(y) 解
_Y_KINK = R["y0"] + ((Z2_PLATE_TOP + 0.125) - R["z0"]) / (R["z1"] - R["z0"]) * (R["y1"] - R["y0"])

Z4_TOP = float(Z["Z4"]["z_top"])
Z4_BODY_TOP = 6.46                 # 派单：Z4 中央槽面 6.46（本体平顶）
Z4_PLATE_TOP = Z4_BODY_TOP + TK - PLATE_EMBED   # 6.635
Z4_PLATE_BOT = Z4_PLATE_TOP - TK                 # 6.455

# 区段起止（相邻区各退 15 mm）
Y1_0, Y1_1 = YF, float(Z["Z1"]["y1"]) - HS
Y2_0, Y2_1 = float(Z["Z1"]["y1"]) + HS, float(Z["Z2"]["y1"]) - HS
Y3_0, Y3_1 = float(Z["Z2"]["y1"]) + HS, float(Z["Z3"]["y1"]) - HS
Y4_0, Y4_1 = float(Z["Z3"]["y1"]) + HS, float(Z["Z4"]["y1"]) - HS
Y5_0, Y5_1 = float(Z["Z4"]["y1"]) + HS, float(Z["Z5"]["y1"]) - HS
Y6_0, Y6_1 = float(Z["Z5"]["y1"]) + HS, YT


# ================================================================ 1. Z1 圆环宽基座
def build_z1(col):
    y0, y1 = Y1_0, Y1_1
    xw, zt = float(Z["Z1"]["x_wall"]), float(Z["Z1"]["z_top"])
    ob = kit.extrude_y("SPD_body_z1", col,
                      [(0.0, Y_SK), (xw, Y_SK), (xw, zt), (0.0, zt)],
                      y0, y1, GU, bevel=0.0, seal=True)
    # 前外角 45° 切肩
    kit.chamfer_plane(ob, (xw - FRONT_SHOULDER, y0, Y_SK), (D45, -D45, 0.0))
    # 尾端 45° 斜接收到 Z2 的 2.30 外墙（缝前 0.35 m 收窄）
    kit.chamfer_plane(ob, (float(Z["Z2"]["x_wall"]), y1, Y_SK), (D45, D45, 0.0))
    # 圆井：r 2.12 / 井底 5.30
    sb = kit.SB()
    kit.cyl_z(sb, 0.0, Y_RING_C, Z_WELL, CUT_TOP, R_WELL, RING_SEGS * 2, GU)
    kit.cut(ob, kit.finish("_CUT_z1_well", sb, col, 0.0, False))
    _flat_x0(ob)
    return _bevel(ob, BT["medium"], 2, 10.0)


# ================================================================ 2. Z2 腰段
def build_z2(col):
    xw, zb = float(Z["Z2"]["x_wall"]), Y_SK
    sb = kit.SB()
    # 主体平顶 5.43（顶板 0.18 叠到 5.605）
    kit.prism_y(sb, [(0.0, zb), (xw, zb), (xw, Z2_BODY_TOP), (0.0, Z2_BODY_TOP)],
                Y2_0, Y2_1, GU)
    # 后端坡补块：坡线-0.30，从顶板折点前 20 mm 开始，压在平顶上
    yk = _Y_KINK - 0.02
    kit.prism_x(sb, [(yk, Z2_BODY_TOP - 0.13), (yk, _ramp_z(yk) - RAIL_H),
                     (Y2_1, _ramp_z(Y2_1) - RAIL_H), (Y2_1, Z2_BODY_TOP - 0.13)],
                0.0, xw, GU)
    ob = kit.finish("SPD_body_z2", sb, col, 0.0, False)
    return _bevel(ob, BT["medium"], 2, 10.0)


# ================================================================ 3. Z3 坡段
def build_z3(col):
    xw = float(Z["Z3"]["x_body"])
    sb = kit.SB()
    # 本体：侧视轮廓沿 X 拉伸（底 4.55，顶 = 坡线-0.30，两段折线）
    kit.prism_x(sb, [(Y3_0, Y_SK), (Y3_1, Y_SK),
                     (Y3_1, _ramp_z(Y3_1) - RAIL_H),
                     (R["y1"] + 0.03, _ramp_z(R["y1"] + 0.03) - RAIL_H),
                     (R["y1"] - 0.03, _ramp_z(R["y1"] - 0.03) - RAIL_H),
                     (Y3_0, _ramp_z(Y3_0) - RAIL_H)],
                0.0, xw, GU)
    ob = kit.finish("SPD_body_z3", sb, col, 0.0, False)
    # 散热槽：Y 0.90..3.00 / X 0..0.95 / 槽底平行 16.3° 主坡，深 0.30（本轮空槽）
    bay = K4["rad_bay"]
    sb = kit.SB()
    kit.box(sb, -0.02, float(bay["x_half"]), float(bay["y0"]), float(bay["y1"]),
            5.30, CUT_TOP, GU)
    cutob = kit.finish("_CUT_z3_bay", sb, col, 0.0, False)
    kit.chamfer_plane(cutob, (0.0, float(bay["y0"]), _ramp_z(float(bay["y0"])) - 0.42),
                      (0.0, 0.88, -2.85))
    kit.cut(ob, cutob)
    _flat_x0(ob)
    return ob


# ================================================================ 4. Z4 高台
def build_z4(col):
    xw = float(Z["Z4"]["x_body"])
    sb = kit.SB()
    kit.prism_y(sb, [(0.0, Y_SK), (xw, Y_SK), (xw, Z4_BODY_TOP), (0.0, Z4_BODY_TOP)],
                Y4_0, Y4_1, GU)
    ob = kit.finish("SPD_body_z4", sb, col, 0.0, False)
    return _bevel(ob, BT["medium"], 2, 10.0)


# ================================================================ 5. Z5 尾槽墙
def build_z5(col):
    xw = float(Z["Z5"]["x_wall"])
    xt = float(Z["Z5"]["x_trench"])
    zf = float(Z["Z5"]["z_floor"])
    zw = float(Z["Z5"]["z_wall"])
    sb = kit.SB()
    # 开口尾槽：槽底 5.55 / 槽墙 1.13..2.10 / 墙顶 6.10（不用布尔挖槽）
    kit.prism_y(sb, [(0.0, Y_SK), (xw, Y_SK), (xw, zw - 0.05), (xw - 0.05, zw),
                     (xt + 0.03, zw), (xt, zw - 0.03), (xt, zf), (0.0, zf)],
                Y5_0, Y5_1, GU)
    # 槽底深黑衬板（四周缩进，杜绝与槽壁共面）
    kit.box(sb, 0.005, xt - 0.02, Y5_0 + 0.02, Y5_1 - 0.02, zf, zf + 0.015, BK)
    # 槽内侧 3 道竖肋（凸进槽内 100 mm，内端压进槽壁 5 mm）
    for f in (0.25, 0.5, 0.75):
        yc = Y5_0 + (Y5_1 - Y5_0) * f
        kit.box(sb, xt - 0.10, xt + 0.005, yc - 0.06, yc + 0.06, zf + 0.02, zw - 0.03, GU)
    ob = kit.finish("SPD_body_z5", sb, col, 0.0, False)
    return ob


# ================================================================ 6. Z6 尾端收分
def build_z6(col):
    sb = kit.SB()
    kit.box(sb, 0.0, 2.10, Y6_0, Y6_1, Y_SK, 6.05, GU)
    ob = kit.finish("SPD_body_z6", sb, col, 0.0, False)
    # 外墙 2.10 -> 1.75 线性收分
    dx = 2.10 - float(Z["Z6"]["x_wall_1"])
    dy = YT - float(Z["Z6"]["y0"])
    n = Vector((dy, dx, 0.0)).normalized()
    kit.chamfer_plane(ob, (2.10, float(Z["Z6"]["y0"]), Y_SK), tuple(n))
    # 外上棱 45° 收边（沿斜墙线）
    nw = Vector((dy, dx, 0.0)).normalized()
    nc = Vector((nw.x + 0.0, nw.y, 1.0)).normalized()
    co = Vector((2.10, float(Z["Z6"]["y0"]), 6.05)) - nw * 0.06 - Vector((0.0, 0.0, 0.06))
    kit.chamfer_plane(ob, tuple(co), tuple(nc))
    # 后端外角 45°
    kit.chamfer_plane(ob, (1.75 - 0.08, YT, Y_SK), (D45, D45, 0.0))
    # 排热格栅腔：Y 16.60..18.40，X 0..1.40，下沉 0.12
    sb = kit.SB()
    kit.box(sb, -0.02, 1.40, 16.70, 18.30, 5.93, 6.10, GU)
    kit.cut(ob, kit.finish("_CUT_z6_grille", sb, col, 0.0, False))
    _flat_x0(ob)
    return _bevel(ob, BT["medium"], 2, 10.0)


# ================================================================ 7. 主缝挡板
def build_baffles(col):
    data = [
        (float(Z["Z1"]["y1"]), 2.24, 4.60, 5.57),
        (float(Z["Z2"]["y1"]), 1.89, 4.60, 5.57),
        (float(Z["Z3"]["y1"]), 1.89, 4.60, 6.60),
        (float(Z["Z4"]["y1"]), 1.89, 4.60, 6.05),
        (float(Z["Z5"]["y1"]), 2.04, 4.60, 6.00),
    ]
    sb = kit.SB()
    for y, x1, z0, z1 in data:
        kit.box(sb, 0.0, x1, y - 0.04, y + 0.04, z0, z1, BK)
    return kit.finish("SPD_baffles", sb, col, 0.0, False)


# ================================================================ 8. 顶板 + 前掠尖角
def build_top_plate(col):
    sb = kit.SB()
    x2 = float(Z["Z2"]["x_wall"]) - K4["top_plate_inset"]
    x34 = float(Z["Z3"]["x_body"]) - K4["top_plate_inset"]
    # Z2 平板
    kit.prism_x(sb, [(Y2_0 + 0.02, Z2_PLATE_BOT), (Y2_0 + 0.02, Z2_PLATE_TOP),
                     (_Y_KINK + 0.02, Z2_PLATE_TOP), (_Y_KINK + 0.02, Z2_PLATE_BOT)],
                0.0, x2, GU)
    # Z2 斜坡板（与 Z3 顶板同斜平面）
    yk = _Y_KINK - 0.02
    kit.prism_x(sb, [(yk, _ramp_z(yk) - 0.305), (yk, _ramp_z(yk) - 0.125),
                     (Y2_1, _ramp_z(Y2_1) - 0.125), (Y2_1, _ramp_z(Y2_1) - 0.305)],
                0.0, x2, GU)
    # Z3 坡板（两段同斜平面，18 cm 厚）
    kit.prism_x(sb, [(Y3_0, _ramp_z(Y3_0) - 0.305), (Y3_0, _ramp_z(Y3_0) - 0.125),
                     (R["y1"] - 0.03, _ramp_z(R["y1"] - 0.03) - 0.125),
                     (R["y1"] + 0.03, _ramp_z(R["y1"] + 0.03) - 0.125),
                     (Y3_1, _ramp_z(Y3_1) - 0.125),
                     (Y3_1, _ramp_z(Y3_1) - 0.305),
                     (R["y1"] + 0.03, _ramp_z(R["y1"] + 0.03) - 0.305),
                     (R["y1"] - 0.03, _ramp_z(R["y1"] - 0.03) - 0.305)],
                0.0, x34, GU)
    # Z4 平板：只覆盖中央槽右侧（X 1.30..1.80），槽面 6.46 露出
    kit.prism_x(sb, [(Y4_0, Z4_PLATE_BOT), (Y4_0, Z4_PLATE_TOP),
                     (Y4_1, Z4_PLATE_TOP), (Y4_1, Z4_PLATE_BOT)],
                1.30, x34, GU)
    ob = kit.finish("SPD_top_plate", sb, col, 0.0, False)
    # 坡段散热槽切穿顶板（槽宽 0..0.95）
    bay = K4["rad_bay"]
    sb = kit.SB()
    kit.box(sb, -0.02, float(bay["x_half"]), float(bay["y0"]), float(bay["y1"]),
            5.30, CUT_TOP, GU)
    cutob = kit.finish("_CUT_plate_bay", sb, col, 0.0, False)
    kit.chamfer_plane(cutob, (0.0, float(bay["y0"]), _ramp_z(float(bay["y0"])) - 0.42),
                      (0.0, 0.88, -2.85))
    kit.cut(ob, cutob)
    # Z1 前端前掠尖角：薄导流板，尖端落在中轴前方，避开圆环前缘 -9.98
    sb = kit.SB()
    kit.prism_z(sb, [(0.0, -10.15), (1.35, -10.15), (0.0, -10.55)], 5.62, 5.68, GU)
    ob2 = kit.finish("SPD_top_plate_tip", sb, col, 0.0, False)
    _bevel(ob2, BT["tiny"], 2, 30.0)
    _flat_x0(ob)
    # 尖角板作为独立岛并入顶板对象：这里直接单独返回会多一件，改为附加对象列表
    return ob, ob2


# ================================================================ 9. 圆环
def build_ring(col):
    sb = kit.SB()
    _half_ring(sb, Y_RING_C, R_WELL, R_RING_OUT, 5.60, Z_RING_TOP, 0.06, RING_SEGS, GU)
    # 井内同心转环（落地 5.30，外缘贴井壁）
    _half_ring(sb, Y_RING_C, 1.86, 2.115, Z_WELL, 5.88, 0.025, RING_SEGS, LG)
    # +X 半周 4 块径向锁块
    for deg in (25.0, 65.0, 115.0, 155.0):
        m = _polar_m4(deg, Y_RING_C)
        kit.lbox(sb, 1.74, 2.10, -0.11, 0.11, 5.86, 5.94, LG, m)
    ob = kit.finish("SPD_ring", sb, col, 0.0, False)
    return _bevel(ob, BT["tiny"], 2, 20.0)


# ================================================================ 10. 圆环桥盖
def build_ring_bridge(col):
    b = K4["bridge"]
    x0, x1 = float(b["x0"]), float(b["x1"])
    y0, y1 = float(b["y0"]), float(b["y1"])
    zt = float(b["z_top"])
    zb = zt - 0.22
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, zb, zt - 0.07, GU)
    ob = kit.finish("SPD_ring_bridge", sb, col, 0.0, False)
    # 两肩 45°（桥宽端上下角）
    kit.chamfer_plane(ob, (x1 - 0.04, 0.5 * (y0 + y1), zt - 0.07 - 0.04), (D45, 0.0, D45))
    kit.chamfer_plane(ob, (x1 - 0.04, 0.5 * (y0 + y1), zb + 0.04), (D45, 0.0, -D45))
    _bevel(ob, BT["small"], 2, 30.0)
    sb = kit.SB()
    # 中央纵筋
    kit.box(sb, 0.0, 0.14, y0 + 0.04, y1 - 0.04, zt - 0.08, zt, GU)
    # 前后各 2 锁耳
    for yc in (y0 - 0.08, y1 + 0.08):
        for xc in (0.85, 2.25):
            kit.box(sb, xc - 0.10, xc + 0.10, yc - 0.05, yc + 0.05, zb, zt - 0.02, LG)
    # 两座桥墩落在 Z1 顶 5.65
    for yc in (y0 + 0.15, y1 - 0.15):
        kit.box(sb, 2.42, 2.64, yc - 0.09, yc + 0.09, 5.65, zb + 0.01, GU)
    add = kit.finish("SPD_ring_bridge_detail", sb, col, 0.0, False)
    _bevel(add, BT["tiny"], 2, 30.0)
    return ob, add


# ================================================================ 11. 护轨
def build_rail(col):
    x0, x1 = float(Z["Z3"]["x_body"]), float(Z["Z3"]["x_wall"])
    y0, y1 = Y3_0, Y4_1
    zt = float(Z["Z4"]["z_top"])
    zb = Z4_BODY_TOP
    sb = kit.SB()
    kit.prism_x(sb, [(y0, _ramp_z(y0) - RAIL_H), (y0, _ramp_z(y0)),
                     (R["y1"], _ramp_z(R["y1"])), (float(Z["Z3"]["y1"]), zt),
                     (y1, zt), (y1, zb), (float(Z["Z3"]["y1"]), zb),
                     (R["y1"], _ramp_z(R["y1"]) - RAIL_H)],
                x0, x1, GU)
    ob = kit.finish("SPD_rail", sb, col, 0.0, False)
    # 外侧 30° 倒棱：两段坡 + 平段各一刀（法向在 X-Z 内与竖直成 30°）
    for ya, za, yb, zb2 in ((R["y0"], R["z0"], R["y1"], R["z1"]),
                            (R["y1"], R["z1"], R["y2"], R["z2"]),
                            (R["y2"], R["z2"], YT, R["z2"])):
        dy, dz = yb - ya, zb2 - za
        L = math.hypot(dy, dz)
        ty, tz = dy / L, dz / L
        nxz = Vector((0.5, 0.0, math.sqrt(3.0) * 0.5))
        ny = -nxz.z * tz / ty if abs(ty) > 1e-9 else 0.0
        n = Vector((nxz.x, ny, nxz.z)).normalized()
        w = 0.04
        co = (x1 - w, ya, za - w / math.tan(math.radians(30.0)))
        kit.chamfer_plane(ob, co, tuple(n))
    return _bevel(ob, BT["small"], 2, 10.0)


# ================================================================ 12. 管台
def build_ledge(col):
    sb = kit.SB()
    def slab(x0, x1, y0, y1, z1, c):
        kit.prism_y(sb, [(x0, Y_SK), (x1, Y_SK), (x1, z1 - c), (x1 - c, z1), (x0, z1)],
                    y0, y1, GU)
    # Z2 管台
    slab(float(Z["Z2"]["x_wall"]) - 0.005, float(K4["ledge"]["x_out"]),
         Y2_0, Y2_1, float(K4["ledge"]["z_z2"]), 0.06)
    # Z4 / Z5 管台（Z4 段内延贴 1.95 外墙，可见外挑仍自 2.25 起）
    slab(float(Z["Z4"]["x_body"]) - 0.005, float(K4["ledge"]["x_out"]),
         Y4_0, float(Z["Z4"]["y1"]) - HS, float(K4["ledge"]["z_z45"]), 0.06)
    slab(float(Z["Z5"]["x_wall"]) - 0.005, float(K4["ledge"]["x_out"]),
         float(Z["Z4"]["y1"]) + HS, Y5_1, float(K4["ledge"]["z_z45"]), 0.06)
    # 低台
    ld = K4["ledge"]
    slab(float(ld["low_x0"]) - 0.005, float(ld["low_x1"]), float(ld["low_y0"]),
         float(ld["low_y1"]), float(ld["low_z"]), 0.10)
    # wye_seat
    ws = K4["wye_seat"]
    slab(float(ws["x0"]) - 0.005, float(ws["x1"]), float(ws["y0"]), float(ws["y1"]),
         float(ws["z_top"]), 0.10)
    ob = kit.finish("SPD_ledge", sb, col, 0.0, False)
    return _bevel(ob, BT["small"], 2, 20.0)


# ================================================================ 13. 尾段承力框
def build_aft_underframe(col):
    a = K4["aft_underframe"]
    y0, y1 = float(a["y0"]), float(a["y1"])
    sb = kit.SB()
    # 主体用凸截面（避免凹多边形耳切漏面），底槽另用一次布尔 cut
    kit.prism_y(sb, [(float(a["x0"]), float(a["z0"])),
                     (float(a["x1"]) - 0.15, float(a["z0"])),
                     (float(a["x1"]), float(a["z0"]) + 0.15),
                     (float(a["x1"]), float(a["z1"]) - 0.35),
                     (float(a["x1"]) - 0.35, float(a["z1"])),
                     (0.0, float(a["z1"]))],
                y0, y1, GU)
    # 外侧面纵向凸梁（嵌入主体 5 mm，外缘 3.505 仍 < 3.55）
    kit.prism_y(sb, [(3.415, 3.05), (3.505, 3.05), (3.505, 3.55), (3.415, 3.55)],
                y0 + 0.25, y1 - 0.25, GU)
    # 3 道横向隔板，打断侧面大平面
    for yc in (12.0, 15.0, 18.0):
        kit.box(sb, 3.415, 3.505, yc - 0.07, yc + 0.07, 2.58, 4.35, GU)
    ob = kit.finish("SPD_aft_underframe", sb, col, 0.0, False)
    # 纵向底槽 0.60 × 0.32
    sb = kit.SB()
    kit.box(sb, 1.30, 1.90, y0 + 0.02, y1 - 0.02, 2.49, 2.82, GU)
    kit.cut(ob, kit.finish("_CUT_aft_slot", sb, col, 0.0, False))
    # 槽顶深黑内衬（另一个小件，与主对象一起返回）
    sb = kit.SB()
    kit.box(sb, 1.31, 1.89, y0 + 0.03, y1 - 0.03, 2.790, 2.810, BK)
    liner = kit.finish("SPD_aft_underframe_detail", sb, col, 0.0, False)
    return ob, liner


# ================================================================ 14. Z4 斜百叶桥
def build_louver_bridge(col):
    sb = kit.SB()
    # 桥横跨 Z4 中央槽：右端坐在顶板（X1.30..1.80），两根桥墩立在槽底 6.46
    for xc in (0.40, 1.00):
        kit.box(sb, xc - 0.05, xc + 0.05, 10.24, 11.36, 6.465, 6.630, GU)
    # 桥框：前 / 后 / 外三条，顶 6.70，底 6.62（沉入顶板 15 mm）
    kit.box(sb, 0.0, 1.55, 10.20, 10.28, 6.620, 6.70, GU)
    kit.box(sb, 0.0, 1.55, 11.32, 11.40, 6.620, 6.70, GU)
    kit.box(sb, 1.395, 1.555, 10.24, 11.36, 6.620, 6.70, GU)
    # 深黑底衬
    kit.box(sb, 0.0, 1.40, 10.20, 11.40, 6.615, 6.628, BK)
    # 6 片 30° 斜叶
    n = 6
    for i in range(n):
        yc = 10.32 + (11.28 - 10.32) * i / (n - 1)
        kit.prism_x(sb, [(yc - 0.055, 6.625), (yc + 0.035, 6.685),
                         (yc + 0.055, 6.670), (yc - 0.035, 6.610)],
                    0.0, 1.38, LG)
    # 中央纵筋压顶
    kit.box(sb, 0.0, 0.10, 10.20, 11.40, 6.68, 6.72, GU)
    ob = kit.finish("SPD_louver_bridge", sb, col, 0.0, False)
    return ob


# ================================================================ 15. Z6 格栅 + U 形护杠
def build_tail_details(col):
    sb = kit.SB()
    # 格栅框（腔内三边，顶 6.05）
    kit.box(sb, 0.0, 1.40, 16.699, 16.76, 5.94, 6.05, GU)
    kit.box(sb, 0.0, 1.40, 18.24, 18.301, 5.94, 6.05, GU)
    kit.box(sb, 1.335, 1.408, 16.695, 18.305, 5.94, 6.05, GU)
    # 深黑腔底衬
    kit.box(sb, 0.0, 1.395, 16.76, 18.24, 5.925, 5.94, BK)
    # 5 片 30° 斜叶
    n = 5
    for i in range(n):
        yc = 16.82 + (18.18 - 16.82) * i / (n - 1)
        kit.prism_x(sb, [(yc - 0.055, 5.950), (yc + 0.035, 6.000),
                         (yc + 0.055, 5.986), (yc - 0.035, 5.936)],
                    0.0, 1.36, LG)
    # U 形 Ø0.10 护杠：+X 半侧 L 形，镜像后接成 U（开口朝前）
    _sweep_tube(sb, [(1.60, 18.45, 6.17), (1.60, 20.18, 6.17), (0.0, 20.18, 6.17)],
                0.05, 10, LG, bend=0.18)
    # 短立柱
    for (x, y) in ((1.60, 18.45), (1.60, 19.30), (0.80, 20.18)):
        kit.box(sb, x - 0.03, x + 0.03, y - 0.03, y + 0.03, 6.04, 6.13, GU)
    ob = kit.finish("SPD_tail_details", sb, col, 0.0, False)
    return ob


# ---------------------------------------------------------------- 自检
def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    xr = []
    boxes = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        vs = [obe.matrix_world @ v.co for v in me.vertices]
        if vs:
            xr.append((min(v.x for v in vs), max(v.x for v in vs)))
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
        obe.to_mesh_clear()

    def zone_w(name, y0, y1, frac):
        ob = bpy.data.objects[name]
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        mx = 0.0
        for v in me.vertices:
            p = obe.matrix_world @ v.co
            mx = max(mx, p.x)
        obe.to_mesh_clear()
        return mx

    widths = {
        "Z1": (zone_w("SPD_body_z1", Y1_0, Y1_1, 0.5), float(Z["Z1"]["x_wall"])),
        "Z2": (zone_w("SPD_body_z2", Y2_0, Y2_1, 0.5), float(Z["Z2"]["x_wall"])),
        "Z3": (zone_w("SPD_rail", 0.0, 1.0, 0.5), float(Z["Z3"]["x_wall"])),
        "Z4": (zone_w("SPD_rail", 0.0, 1.0, 0.5), float(Z["Z4"]["x_wall"])),
        "Z5": (zone_w("SPD_body_z5", Y5_0, Y5_1, 0.5), float(Z["Z5"]["x_wall"])),
    }
    # Z6 收分：前端 / 后端分别取
    ob = bpy.data.objects["SPD_body_z6"]
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    z6_lo = max((obe.matrix_world @ v.co).x for v in me.vertices
                if (obe.matrix_world @ v.co).y <= Y6_0 + 0.35)
    z6_hi = max((obe.matrix_world @ v.co).x for v in me.vertices
                if (obe.matrix_world @ v.co).y >= Y6_1 - 0.30)
    obe.to_mesh_clear()

    def obj_maxz(name, y0=None, y1=None):
        ob = bpy.data.objects[name]
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        zs = [(obe.matrix_world @ v.co).z for v in me.vertices
              if (y0 is None or y0 <= (obe.matrix_world @ v.co).y <= y1)]
        obe.to_mesh_clear()
        return max(zs) if zs else None

    eng_x = 0.0
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        for v in me.vertices:
            p = obe.matrix_world @ v.co
            if p.y >= 10.54:
                eng_x = max(eng_x, p.x)
        obe.to_mesh_clear()

    out = dict(a)
    out.update({
        "zone_width": {k: [round(v[0], 4), v[1], round(v[0] - v[1], 4)]
                       for k, v in widths.items()},
        "z6_width": [round(z6_lo, 4), round(z6_hi, 4)],
        "z4_crest": round(obj_maxz("SPD_rail", 4.30, 11.45), 4),
        "z4_plate": round(obj_maxz("SPD_top_plate", 4.38, 11.45), 4),
        "z5_wall_top": round(obj_maxz("SPD_body_z5"), 4),
        "eng_max_x_y10_54": round(eng_x, 4),
        "min_x": round(min(x[0] for x in xr), 5),
        "max_x": round(max(x[1] for x in xr), 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "boxes": boxes,
    })
    import bmesh as _bm
    bad_e, bad_f = [], []
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = _bm.new()
        bm.from_mesh(me)
        for e in bm.edges:
            if len(e.link_faces) != 2:
                bad_e.append([ob.name, [round(c, 3) for c in (obe.matrix_world @ e.verts[0].co)],
                              [round(c, 3) for c in (obe.matrix_world @ e.verts[1].co)]])
        for f in bm.faces:
            if f.calc_area() < 1e-6:
                bad_f.append([ob.name, [round(c, 3) for c in (obe.matrix_world @ f.calc_center_median())]])
        bm.free()
        obe.to_mesh_clear()
    out["bad_edges"] = bad_e[:12]
    out["bad_faces"] = bad_f[:16]
    print("DSH_SPD_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_z1(col))
    made.append(build_z2(col))
    made.append(build_z3(col))
    made.append(build_z4(col))
    made.append(build_z5(col))
    made.append(build_z6(col))
    made.append(build_baffles(col))
    # 顶板 + 前端尖角：两块几何按同一构件交回，尖角另挂
    tp, tip = build_top_plate(col)
    made.append(tp)
    made.append(tip)
    made.append(build_ring(col))
    br, badd = build_ring_bridge(col)
    made.append(br)
    made.append(badd)
    made.append(build_rail(col))
    made.append(build_ledge(col))
    af, aflin = build_aft_underframe(col)
    made.append(af)
    made.append(aflin)
    made.append(build_louver_bridge(col))
    made.append(build_tail_details(col))
    # 倒角最后统一挂：作用在布尔/切角后的最终拓扑上
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
