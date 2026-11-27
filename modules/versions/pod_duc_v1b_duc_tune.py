# -*- coding: utf-8 -*-
"""B5 前外挂 A1.A 橙舱 + DUC 双层竖排进气涵道 + 腰部 3 块竖向暗甲货舱（v1）

依据：briefs/B5_pod_duc_v1.md、Design.jpg（3/4 主参考图）、spaceship_3view.jpg（侧/正视）、
      docs/BUILD_CONVENTIONS.md §4e（反同质化）与 §4f（D034 三级缝隙粗细）。

对象（6 件，只建 +X 右舷，镜像由主控做）：
  1 POD_a1a_shell_01   前厚肩领块 + 主侧橙甲段 + 深炭防撞托底梁（一级暗缝底衬在 details）
  2 POD_a1a_details_01 35 mm 主分缝底衬、5 道横向压筋带、1 条三级竖向刻槽、托底梁加强肋
  3 DUC_intake_01      上下双叠竖向大倒角深炭进气罩（0.53 m 纯黑深喉 + 3 斜导流叶 + 中分竖隔板）
  4 POD_waist_blocks_01 3 块深炭竖向八角重工箱体（2 道抱箍筋 / 顶部吊耳 / 底部折边）
                        + 缝内横向主梁 / 竖向腹板 + 通长主承力纵梁 + 尾端门式框
  5 POD_mounts_01      贴 FWD_core_fwd_01 外壁的 2 组膝撑 + 3 组肩梁吊架 + 3 组货舱块 A 形吊架
  6 POD_bolts_01       沉头六角螺栓（外板 / 法兰 / 抱箍 / 托底梁）

装配口径（与 FWD_wedge v5 / MID_08 无可见穿模、零悬空）：
  - 内侧面 X=4.30，比 FWD_core_fwd_01 外壁 X=4.35 埋入 50 mm；外立面 X=7.65（内收于 08 的 8.80）。
  - Z 顶部 2.65（肩领块 2.85），在 FWD_shoulder_front_01 外底沿 3.05..3.35 下留 0.2..0.5 m 一级暗缝。
  - 底 -3.00（托底梁 -3.05），Y 后端 -4.55（尾端框 -4.48），与 08 前端 -4.25 留 230 mm 暗缝。
  - FWD_waist_truss_01 的暴露肋/冷却管（X<=4.70）被本外挂舱内壁包覆，属设计内隐藏交叠，不外露。
"""
import json
import math

import bpy
from mathutils import Vector, Matrix

import spec
from modules import ship_kit as kit

OR, GU, BK, WH, LG, RL = kit.OR, kit.GU, kit.BK, kit.WH, kit.LG, kit.RL
BT = spec.BEVEL_TIERS

# ---------------------------------------------------------------- 规格（briefs/B5_pod_duc_v1.md）
Y_DUC_MOUTH = -16.65
Y_DUC_BACK = -15.92          # 埋入肩领块 30 mm
Y_COL_F, Y_COL_B = -15.95, -14.15
Y_MAIN_F, Y_MAIN_B = -14.115, -9.90   # 35 mm 二级主分缝（-14.15..-14.115）
Y_BLOCKS = [(-9.65, -8.15), (-7.85, -6.35), (-6.05, -4.55)]
X_IN, X_OUT = 4.30, 7.65
Z_BOT, Z_TOP = -3.00, 2.65
Z_COL_TOP = 2.85
X_BLK_OUT = 6.95
Z_BLK_BOT, Z_BLK_TOP = -2.95, 1.85
DUC_X0, DUC_X1 = 4.65, 7.35
DUC_PORTS = ((0.05, 2.40), (-2.75, -0.35))
DUC_C = 0.38
DUC_WALL = 0.26

COL_XZ = [(4.30, -2.80), (4.52, -3.00), (7.45, -3.00), (7.65, -2.80),
          (7.65, 2.63), (7.42, Z_COL_TOP), (4.50, Z_COL_TOP), (4.30, 2.63)]
MAIN_XZ = [(4.30, -2.65), (4.66, -3.00), (7.34, -3.00), (7.65, -2.65),
           (7.65, 2.25), (7.25, Z_TOP), (4.70, Z_TOP), (4.30, 2.25)]
SKID_XZ = [(4.42, -2.55), (7.60, -2.55), (7.60, -2.95), (7.48, -3.05),
           (4.54, -3.05), (4.42, -2.95)]
BLK_XZ = kit.chamfer_rect(X_IN, X_BLK_OUT, Z_BLK_BOT, Z_BLK_TOP, 0.30)
BLK_LIP_XZ = kit.chamfer_rect(4.45, 6.68, -3.03, -2.86, 0.035)
RIBS_Z = (-1.34, -1.12, -0.90, -0.68, -0.46)
BELT_Z = (-1.15, 0.72)
LUG_X = (4.98, 5.28)
BEAM_X = (4.30, 4.92)
BEAM_Z = (2.08, 2.42)
REAR_Y = (-4.63, -4.48)


# ================================================================ 几何小工具
def _loop_wall(sb, A, B, mat):
    n = len(A)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def _ring_faces(sb, A, B, mat):
    n = len(A)
    for i in range(n):
        j = (i + 1) % n
        sb.face([A[i], A[j], B[j], B[i]], mat)


def _ring_y(sb, outer, inner, y0, y1, mat):
    """XZ 双环沿 Y 拉伸成封闭环体（法兰 / 耐磨唇圈）。"""
    n = len(outer)
    if len(inner) != n:
        raise RuntimeError("ring_y: %d/%d" % (len(outer), len(inner)))
    A = [(x, y0, z) for x, z in outer]
    B = [(x, y1, z) for x, z in outer]
    a = [(x, y0, z) for x, z in inner]
    b = [(x, y1, z) for x, z in inner]
    for i in range(n):
        j = (i + 1) % n
        sb.face([A[i], A[j], a[j], a[i]], mat)
        sb.face([b[i], b[j], B[j], B[i]], mat)
        sb.quad(A[i], A[j], B[j], B[i], mat)
        sb.quad(a[j], a[i], b[i], b[j], mat)


def _ring_xy(sb, xo0, xo1, yo0, yo1, xi0, xi1, yi0, yi1, z0, z1, mat):
    """矩形环沿 Z 拉伸（抱箍筋）。"""
    O = [(xo0, yo0), (xo1, yo0), (xo1, yo1), (xo0, yo1)]
    I = [(xi0, yi0), (xi1, yi0), (xi1, yi1), (xi0, yi1)]
    A = [(x, y, z0) for x, y in O]
    B = [(x, y, z1) for x, y in O]
    a = [(x, y, z0) for x, y in I]
    b = [(x, y, z1) for x, y in I]
    for i in range(4):
        j = (i + 1) % 4
        sb.face([A[i], A[j], a[j], a[i]], mat)
        sb.face([b[i], b[j], B[j], B[i]], mat)
        sb.quad(A[i], A[j], B[j], B[i], mat)
        sb.quad(a[j], a[i], b[i], b[j], mat)


def _strut(sb, a, b, w, mat, ext=0.02):
    """两点间方截面斜撑（端部各多伸 ext，保证嵌进上下接头）。"""
    A = Vector(a)
    B = Vector(b)
    d = B - A
    L = d.length
    if L < 1e-6:
        return
    Z = d / L
    up = Vector((0.0, 0.0, 1.0))
    if abs(Z.dot(up)) > 0.95:
        up = Vector((1.0, 0.0, 0.0))
    X = up.cross(Z).normalized()
    Y = Z.cross(X).normalized()
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = A
    kit.lbox(sb, -w * 0.5, w * 0.5, -w * 0.5, w * 0.5, -ext, L + ext, mat, m)


def _pad(sb, cx, cy, z_surf, mat=GU, sx=0.30, sy=0.22, h=0.045):
    """贴在水平顶面的吊架脚座（下沉 12 mm 进母体）。"""
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    z0, z1 = z_surf - 0.012, z_surf + h
    kit.prism_y(sb, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)],
                cy - sy * 0.5, cy + sy * 0.5, mat)


def _bolt_x(sb, x, y, z, af=0.042, rise=0.010):
    m = Matrix(((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    kit.hex_frustum(sb, m, af, -0.004, rise, 0.003, LG)


def _bolt_front(sb, x, y, z, af=0.042, rise=0.010):
    m = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    kit.hex_frustum(sb, m, af, -0.004, rise, 0.003, LG)


def _sh(y):
    """FWD_wedge v5 肩梁外底沿 (x_out, z_bot)：与 mod_B1_fwd_wedge 同口径，用于吊架对位。"""
    if y >= -10.189:
        t = (y + 10.189) / 5.904
        return 6.65 + 0.40 * t, 3.2089 + (3.050 - 3.2089) * (y + 10.189) / 4.989
    t = (y + 15.470) / 5.251
    return 4.55 + 2.10 * t, 3.350 + (3.050 - 3.350) * t


# ================================================================ 1. A1.A 主壳
def build_shell(col):
    sb = kit.SB()
    # 前厚肩领块 | 顶高 +0.20 m、顶/底小 45° 倒角，给 DUC 一个平整安装面 | 贴 core 外壁
    kit.prism_y(sb, COL_XZ, Y_COL_F, Y_COL_B, OR)
    # 主侧橙甲段 | 厚重 45° 上下倒角肩 | 与肩领块留 35 mm 二级主分缝
    kit.prism_y(sb, MAIN_XZ, Y_MAIN_F, Y_MAIN_B, OR)
    # 深炭防撞托底梁 | 包住下部倒角肩并下探 50 mm | 与壳体共面埋入
    kit.prism_y(sb, SKID_XZ, -15.90, -9.86, GU)
    ob = kit.finish("POD_a1a_shell_01", sb, col, bevel=0.0)
    # 45° 工艺折面不被 2 cm 倒角吃掉，只倒 90° 结构棱
    kit.add_bevel(ob, BT["small"], segments=2, angle_deg=60.0)
    return ob


# ================================================================ 2. A1.A 细节
def build_details(col):
    sb = kit.SB()
    # 35 mm 主分缝深黑底衬 | 埋入两侧 35 mm，外立面退 90 mm 形成可读暗槽 | 独立薄板
    kit.prism_y(sb, kit.chamfer_rect(4.36, 7.56, -2.70, 2.42, 0.06),
                -14.185, -14.080, BK)
    # 5 道横向压筋带 | 对应 Design.jpg A1.A 标下细密横筋，带高 0.98 m | 压在 75% 干净面下方
    for zc in RIBS_Z:
        poly = [(7.630, zc - 0.048), (7.686, zc - 0.024),
                (7.686, zc + 0.024), (7.630, zc + 0.048)]
        kit.prism_y(sb, poly, -14.02, -9.98, OR)
    # 1 条三级竖向细刻槽 | 上部干净面唯一刻线，8 mm 面差读作深槽 | 黑条嵌入橙甲 1 cm
    kit.prism_y(sb, [(7.638, -0.28), (7.658, -0.28), (7.658, 2.20), (7.638, 2.20)],
                -12.357, -12.343, BK)
    # 托底梁 3 道竖向加强肋 | 均分承力 | 贴在梁外立面 3 cm
    for yc in (-15.15, -13.40, -11.65):
        kit.prism_y(sb, [(7.585, -3.02), (7.625, -3.02), (7.625, -2.66), (7.585, -2.66)],
                    yc - 0.045, yc + 0.045, GU)
    return kit.finish("POD_a1a_details_01", sb, col, bevel=0.004, bevel_segments=1)


# ================================================================ 3. DUC 双层竖排进气
def _duct_cup(sb, x0, x1, z0, z1):
    """单只进气罩：外壳壁 + 45° 前唇 + 0.53 m 纯黑深喉（同一封闭流形，无布尔）。"""
    O = kit.chamfer_rect(x0, x1, z0, z1, DUC_C)
    Of = kit.chamfer_rect(x0 + 0.10, x1 - 0.10, z0 + 0.10, z1 - 0.10, 0.30)
    If = kit.chamfer_rect(x0 + 0.21, x1 - 0.21, z0 + 0.21, z1 - 0.21, 0.28)
    Iset = kit.chamfer_rect(x0 + DUC_WALL, x1 - DUC_WALL, z0 + DUC_WALL, z1 - DUC_WALL, 0.26)
    yb, y1, yf = Y_DUC_BACK, Y_DUC_MOUTH + 0.10, Y_DUC_MOUTH
    y1i, yt = yf + 0.09, yf + 0.55
    l0 = [(x, yb, z) for x, z in O]
    l1 = [(x, y1, z) for x, z in O]
    l2 = [(x, yf, z) for x, z in Of]
    sb.tri_cap(l0, GU, "xz")           # 后盖（埋入肩领块）
    _loop_wall(sb, l0, l1, GU)         # 深炭罩壳外壁
    _loop_wall(sb, l1, l2, GU)         # 45° 前倒棱
    m1 = [(x, yf, z) for x, z in If]
    _ring_faces(sb, l2, m1, LG)        # 亮钢耐磨前唇
    m2 = [(x, y1i, z) for x, z in Iset]
    _loop_wall(sb, m1, m2, LG)         # 唇内喇叭导流面
    m3 = [(x, yt, z) for x, z in Iset]
    _loop_wall(sb, m2, m3, BK)         # 深喉腔壁
    sb.tri_cap(m3, BK, "xz")           # 纯黑喉底


def build_duc(col):
    sb = kit.SB()
    for (z0, z1) in DUC_PORTS:
        _duct_cup(sb, DUC_X0, DUC_X1, z0, z1)
        # 进气罩根部安装法兰 | 每口独立环，压住橙甲 70 mm | 与罩壳外壁重叠
        outer = kit.chamfer_rect(DUC_X0 - 0.055, DUC_X1 + 0.055, z0 - 0.055, z1 + 0.055, 0.43)
        inner = kit.chamfer_rect(DUC_X0 + 0.005, DUC_X1 - 0.005, z0 + 0.005, z1 - 0.005, 0.375)
        _ring_y(sb, outer, inner, -16.02, -15.93, GU)
    # 0.40 m 深暗分隔梁 | 两口气动隔离 + 前脸暗腔 | 退到唇口后 0.11 m
    kit.prism_y(sb, kit.chamfer_rect(4.72, 7.28, -0.36, 0.06, 0.05), -16.54, -15.92, GU)
    # 分隔梁 3 道竖向压筋 | 拉出重工节奏 | 凸出 30 mm
    for xc in (5.20, 6.00, 6.80):
        kit.prism_y(sb, kit.chamfer_rect(xc - 0.05, xc + 0.05, -0.30, 0.00, 0.015),
                    -16.57, -16.54, GU)
    # 每口 3 片 28° 下倾导流叶（压在下半腔，上半留纯黑深腔）+ 中分竖隔板
    for (z0, z1) in DUC_PORTS:
        zs = z0 + 0.44, z0 + 0.84, z0 + 1.24
        for zc in zs:
            pts = [(-16.32, zc + 0.012), (-16.02, zc - 0.150),
                   (-16.02, zc - 0.196), (-16.32, zc - 0.034)]
            kit.prism_x(sb, pts, DUC_X0 + 0.24, DUC_X1 - 0.24, GU)
        # 竖隔板前后都吃进结构：z 向嵌进罩壳内壁 40 mm，后缘嵌进喉底 40 mm
        pts_xy = [(5.94, -16.54), (6.00, -16.57), (6.06, -16.54),
                  (6.06, -16.06), (5.94, -16.06)]
        kit.prism_z(sb, pts_xy, z0 + 0.22, z1 - 0.22, GU)
    return kit.finish("DUC_intake_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 4. 腰部 3 块暗甲货舱
def build_waist(col):
    sb = kit.SB()
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        # 45° 大切角八角重工箱体 | 外立面内收 0.70 m 形成阶差 | 内壁埋入 core 50 mm
        kit.prism_y(sb, BLK_XZ, y0, y1, GU)
        # 2 道横向加强抱箍筋 | 25% / 72% 高度，箍住外立面与两端面 | 环带埋入箱体 20 mm
        for zc in BELT_Z:
            _ring_xy(sb, 4.275, 6.985, y0 - 0.045, y1 + 0.045,
                     4.325, 6.935, y0 + 0.020, y1 - 0.020,
                     zc - 0.045, zc + 0.045, GU)
        # 底部防撞折边 | 内收 0.27 m，托住箱底 | 埋入箱底 90 mm
        kit.prism_y(sb, BLK_LIP_XZ, y0 + 0.04, y1 - 0.04, GU)
        # 顶部挂接耳座（每块 2 组）| 双耳 + 亮钢销轴 | 耳板焊在箱顶
        for yy in (y0 + 0.30, y1 - 0.30):
            for sy in (-1.0, 1.0):
                poly = [(4.98, 1.84), (5.28, 1.84), (5.28, 2.02),
                        (5.20, 2.10), (4.98, 2.10)]
                yA = yy + sy * 0.072 - 0.020
                yB = yy + sy * 0.072 + 0.020
                kit.prism_y(sb, poly, yA, yB, GU)
            kit.cyl_y(sb, 5.13, 1.985, yy - 0.105, yy + 0.105, 0.030, 14, LG)

    # 缝内横向主梁 | 3 道一级缝各上下双梁，串联至 core | 两端埋入相邻块 0.12 m
    gaps = [(Y_MAIN_B, Y_BLOCKS[0][0]), (Y_BLOCKS[0][1], Y_BLOCKS[1][0]),
            (Y_BLOCKS[1][1], Y_BLOCKS[2][0])]
    for (ga, gb) in gaps:
        for (z0, z1) in ((-2.62, -2.38), (1.55, 1.80)):
            kit.prism_y(sb, kit.chamfer_rect(4.30, 6.70, z0, z1, 0.025),
                        ga - 0.12, gb + 0.12, GU)
        # 竖向深黑腹板 | 退到 core 表面，缝内见深度 | 与横梁交叉
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.05, -2.62, 1.80, 0.03),
                    ga + 0.015, gb - 0.015, BK)

    # 通长黑色主承力纵梁 | 贴 core 外壁 Z 2.08..2.42 | 3 块货舱块经吊板挂于其下
    kit.prism_y(sb, kit.chamfer_rect(BEAM_X[0], BEAM_X[1], BEAM_Z[0], BEAM_Z[1], 0.03),
                -9.88, -4.58, BK)
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        # 纵梁抱箍
        kit.prism_y(sb, kit.chamfer_rect(4.28, 4.94, 2.06, 2.44, 0.025),
                    yc - 0.06, yc + 0.06, GU)
        # 2 道吊板 | 纵梁底 -> 箱顶（桥接 0.23 m 缝）
        for yy in (yc - 0.30, yc + 0.30):
            kit.prism_y(sb, kit.chamfer_rect(4.62, 4.90, 1.82, 2.12, 0.03),
                        yy - 0.035, yy + 0.035, GU)
    # 尾端门式框 | 收住 3 块尾部，留 230 mm 暗缝给 08 | 埋入第 3 块 70 mm
    _ring_y(sb, kit.chamfer_rect(4.30, 6.80, -2.92, 1.82, 0.05),
            kit.chamfer_rect(4.62, 6.48, -2.62, 1.55, 0.05),
            REAR_Y[0], REAR_Y[1], GU)
    return kit.finish("POD_waist_blocks_01", sb, col, bevel=0.007, bevel_segments=1)


# ================================================================ 5. 吊架
def build_mounts(col):
    sb = kit.SB()
    # 2 组膝撑 | 贴 core 外壁 X=4.35，撑肩领块顶面 | 埋入壁 50 mm / 顶面 10 mm
    GUS = [(4.30, 3.74), (5.55, 2.86), (4.52, 2.86), (4.30, 2.64)]
    for y0, y1 in ((-15.78, -15.66), (-15.10, -14.98)):
        kit.prism_y(sb, GUS, y0, y1, GU)
    # 3 组肩梁吊架 | 抓肩梁外底沿（x_out-0.02..x_out-0.30），下埋主壳顶 | 0.14 m 厚承力肋
    for y in (-13.55, -12.15, -10.55):
        xo, zb = _sh(y)
        kit.prism_y(sb, kit.chamfer_rect(xo - 0.30, xo - 0.02, 2.58, zb + 0.22, 0.04),
                    y - 0.07, y + 0.07, GU)
        # 顶部铆接垫板 | 预留给肩梁底面，装配后埋入 | 压在吊架肋顶
        kit.prism_y(sb, kit.chamfer_rect(xo - 0.34, xo - 0.01, zb + 0.16, zb + 0.28, 0.025),
                    y - 0.11, y + 0.11, GU)
    # 3 组 A 形吊架 | 每块货舱 2 斜撑汇交肩梁外底沿，脚座焊在箱顶 | 镂空三角
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        xo, zb = _sh(yc)
        top = (xo - 0.10, yc, zb + 0.22)
        # A 形吊架顶部铆接垫块 | 收在肩梁外立面以内，只从底面探出 | 收住两根斜撑
        _pad(sb, xo - 0.21, yc, zb + 0.12, sx=0.30, sy=0.30, h=0.15)
        for yy in (yc - 0.34, yc + 0.34):
            _pad(sb, 6.02, yy, Z_BLK_TOP)
            _strut(sb, (6.02, yy, Z_BLK_TOP + 0.045), top, 0.13, GU)
    return kit.finish("POD_mounts_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 6. 螺栓
def build_bolts(col):
    sb = kit.SB()
    for y in (-13.60, -12.00, -10.60):
        _bolt_x(sb, 7.648, y, 2.05)
    for y in (-13.40, -10.80):
        _bolt_x(sb, 7.648, y, -0.24, af=0.040, rise=0.009)
    # DUC 根部法兰四周 6 颗
    for z in (-2.25, 0.00, 2.55):
        _bolt_front(sb, 4.46, -15.952, z)
        _bolt_front(sb, 7.49, -15.952, z)
    # 分隔梁 2 颗
    for x in (5.60, 6.35):
        _bolt_front(sb, x, -16.545, -0.15, af=0.036, rise=0.009)
    # 抱箍筋外立面 3 颗 × 6 道
    for (y0, y1) in Y_BLOCKS:
        for zc in BELT_Z:
            for yy in (y0 + 0.35, 0.5 * (y0 + y1), y1 - 0.35):
                _bolt_x(sb, 6.988, yy, zc, af=0.040, rise=0.009)
    # 托底梁 2 颗
    for y in (-15.30, -9.95):
        _bolt_x(sb, 7.596, y, -2.82, af=0.036, rise=0.008)
    return kit.finish("POD_bolts_01", sb, col, bevel=0.0, seal=False)


# ================================================================ 自检
def _audit(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    lo, hi = a["bbox"]
    fails = []
    checks = (("min_x", lo[0], 4.20, ">="), ("max_x", hi[0], 7.75, "<="),
              ("min_y", lo[1], -16.75, ">="), ("max_y", hi[1], -4.40, "<="))
    for key, val, lim, op in checks:
        ok = val >= lim - 1e-6 if op == ">=" else val <= lim + 1e-6
        if not ok:
            fails.append("%s %.4f %s %.4f" % (key, val, op, lim))
    out = dict(a)
    out["limits"] = {"min_x": 4.20, "max_x": 7.75, "min_y": -16.75, "max_y": -4.40}
    out["fails"] = fails
    print("DSH_B5_AUDIT " + json.dumps(out, ensure_ascii=False))
    if fails:
        raise RuntimeError("B5 bbox 越界: " + "; ".join(fails))


# ================================================================ 入口
def build(ctx):
    col = ctx["collection"]
    made = [build_shell(col), build_details(col), build_duc(col),
            build_waist(col), build_mounts(col), build_bolts(col)]
    names = [o.name for o in made]
    _audit(names)
    return names
