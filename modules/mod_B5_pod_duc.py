# -*- coding: utf-8 -*-
"""B5 前外挂 A1.A 橙舱 v4 + DUC 双层竖排进气涵道 + 腰舱错落腹挂货舱

R9a 改法（依据 briefs/R9a_pod_waist_rhythm.md、爆炸图 06. MODULAR VENTRAL CARGO PODS）：
  1 下排 3 个矮壮腹挂货舱（原 3 根细高竖砖）：Z -4.25..0.35，比 08 底沿 -3.3734 探出 0.88 m；
     X 4.275..6.82（< 7.05，与 08 内缘 7.0922 留 0.27 m 净隙）；四角 45° 切角 + 底部重工
     围框脚架 + 中部横向卡箍（黑槽 + 上下凸筋）+ 检修盖 + 拉手槽；
  2 纵向错落下沉：Y -9.65..-6.55 / -5.75..-2.65 / -1.95..+1.15（各 3.10 m，缝 0.80 / 0.70），
     后两舱探入 08 前下方内侧，底部拉出两级阶梯；
  3 上排 2 道横向叠放深炭装甲箱（Y -9.70..-4.35 / X 4.275..6.86）：
     下箱 Z 0.55..1.65、上箱 Z 1.85..2.95，中间 0.20 m 大暗缝（深黑背板 + 4 道 GU 连接骨），
     外表面上下双条装甲板 + 横向深黑工艺槽 + 3 道竖向加强筋；
  4 腰舱连接件收进吊架压板：A 形吊架脚座改压在装甲箱顶 Z=2.95，挂点 X/Y 冻结。

冻结：A1.A 前框/主箱/顶盖/DUC_intake_01 外形与位置零漂移；DUC bbox 冻结校验保留；
      生根面 X=4.275（A1.A 4.30）埋入 FWD_core_wall X=4.35 共 50–75 mm。
Z 一律 spec 基准；坐标系 +X 右舷，只建单侧。
"""
import json
import math

import bpy
from mathutils import Vector, Matrix

import spec
from modules import ship_kit as kit

OR, GU, BK, WH, LG, RL = kit.OR, kit.GU, kit.BK, kit.WH, kit.LG, kit.RL
BT = spec.BEVEL_TIERS
V3 = spec.POD_A1A_V3
IF_POD = spec.INTERFACES["POD_DUC"]

# ---------------------------------------------------------------- 规格 / 冻结接口
Y_DUC_MOUTH = -16.65
Y_DUC_BACK = -15.92          # 埋入肩领块 30 mm
Y_FRAME_F = IF_POD["a1a_y"][0]          # -15.95 前框前缘
Y_FRAME_B = -14.15                      # 前框后缘（v2 实测，保持）
Y_MAIN_F = Y_FRAME_B + V3["duc_split_seam"]   # -14.11，40 mm 二级缝
Y_MAIN_B = -9.90
Y_LID_B = IF_POD["a1a_y"][1]            # -9.86
X_IN = V3["root_x"]                     # 4.30 生根面
X_OUT = 7.65
SIDE_INSET = V3["side_inset"]           # 0.06
X_SHELL = X_OUT - SIDE_INSET            # 7.59 内嵌侧板
Z_FRAME_TOP = 2.85
Z_TOP = 2.65
Z_BODY_BOT = -2.55
Z_STEP1 = -2.80
Z_BOT = -3.05
BLK_ROOT = IF_POD["waist_x_in"]         # 4.275
DUC_X0, DUC_X1 = 4.65, 7.35
DUC_PORTS = ((0.05, 2.40), (-2.75, -0.35))
DUC_C = 0.38
DUC_WALL = 0.26
MOUNT_YC = (-8.90, -7.10, -5.30)        # 冻结：A 形吊架组位置（不随块长变化）
MOUNT_TOP = 3.15
MOUNT_X1 = 5.72

# 35° 上前大切角：0.80 m 为沿斜面长度
CH_ANG = math.radians(V3["front_top_chamfer_deg"])
CH_RUN = V3["front_top_chamfer_len"] * math.cos(CH_ANG)
CH_DROP = V3["front_top_chamfer_len"] * math.sin(CH_ANG)
Y_CH_TOP = Y_MAIN_F + CH_RUN
Z_CH_END = Z_TOP - CH_DROP
CH_CUT = ((0.0, Y_CH_TOP, Z_TOP), (0.0, -math.sin(CH_ANG), math.cos(CH_ANG)))

# 独立顶盖：一级暗缝 0.15 + 板厚 0.10，向舷外悬挑 0.15
LID_GAP = 0.15
Z_LID0 = Z_TOP + LID_GAP
Z_LID1 = Z_LID0 + 0.10
X_LID_OUT = X_OUT + V3["lid_overhang"]

# 侧板 / 框体
RAIL = 0.18
Y_PANEL_F = Y_CH_TOP + 0.055           # 顶梁从前切角顶端之后起
Y_PANEL_B = Y_MAIN_B - RAIL
Z_PANEL_LO = Z_BODY_BOT + RAIL
Z_PANEL_HI = Z_TOP - RAIL
RIB_Z0, RIB_DZ = -1.34, 0.22
RIBS_Z = tuple(RIB_Z0 + i * RIB_DZ for i in range(V3["mid_ribs_n"]))
RIB_Y0, RIB_Y1 = -12.80, -10.55

COL_TOP = 2.63

# R9a 腰舱重排：下排 3 个矮壮腹挂货舱（错落下沉）+ 上排 2 道横向叠放装甲箱
POD_Z0, POD_Z1 = -4.25, 0.35            # 腹挂货舱 Z（比 08 底沿 -3.3734 探出 0.88）
POD_X0, POD_X1 = BLK_ROOT, 6.82         # X < 7.05（08 内缘 7.0922，净隙 0.27）
POD_CH = 0.55                           # 侧视四角 45° 切角
POD_XF = 6.844                          # Y > -4.0 区域外凸上限（< 6.85）
POD_FZ = -3.55                          # 底托框顶面
Y_PODS = ((-9.65, -6.55), (-5.75, -2.65), (-1.95, 1.15))
BELT_Z0, BELT_Z1 = -1.70, -1.20         # 中部横向卡箍带
BELT_GROOVE = (-1.58, -1.32)            # 卡箍中间深黑槽
HANDLE_Z = -3.05                        # 外立面拉手槽中心
HATCH_Z_POD = -2.55                     # 外立面检修盖中心
BOX_Y0, BOX_Y1 = -9.70, -4.35           # 上排横箱 Y
BOX_X1 = 6.86                           # 横箱主箱体外表面
BOX_Z_LO = (0.55, 1.65)                 # 下横箱
BOX_Z_HI = (1.85, 2.95)                 # 上横箱
BOX_SEAM_Z = (1.65, 1.85)               # 两箱之间 0.20 大暗缝
CARGO_SEAM_Z = (0.35, 0.55)             # 舱顶与下横箱之间 0.20 暗缝
BOX_RIBS_Y = (BOX_Y0 + 1.01, 0.5 * (BOX_Y0 + BOX_Y1), BOX_Y1 - 1.01)
HYD_YC = 0.5 * (Y_PODS[0][1] + Y_PODS[1][0])

# L 型三级刻槽中心线（YZ 立面，13 mm 宽 / 6 mm 面差）
L_SLOT = [(-12.348, -0.18), (-12.348, 1.90), (-12.16, 2.088), (-10.92, 2.088)]
# 主箱侧板检修盖（内嵌侧板面 X=7.59）与顶盖维护舱口
HATCH_SIDE = ((-10.35, 1.72), (-12.55, -1.95))
HATCH_TOP = (5.58, 6.62, -13.27, -12.53)
TIE_YC = (-15.20, -13.20, -11.20)
SKID_RIBS_Y = (-15.15, -13.40, -11.65)

# v2 实测冻结（DUC_intake_01 零漂移判据）
DUC_BBOX_FROZEN = ((4.585, -16.65, -2.805), (7.415, -15.92, 2.455))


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
    """XZ 双环沿 Y 拉伸成封闭环体（法兰 / 压环 / 管箍）。"""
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



def _bolt_x(sb, x, y, z, af=0.042, rise=0.010):
    m = Matrix(((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    kit.hex_frustum(sb, m, af, -0.004, rise, 0.003, LG)


def _bolt_front(sb, x, y, z, af=0.042, rise=0.010):
    m = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    kit.hex_frustum(sb, m, af, -0.004, rise, 0.003, LG)


def _bolt_z(sb, x, y, z, af=0.036, rise=0.009):
    m = Matrix.Identity(4)
    m.translation = Vector((x, y, z))
    kit.hex_frustum(sb, m, af, -0.004, rise, 0.003, LG)


def _strip_yz(sb, path, half_w, x0, x1, mat):
    """YZ 立面内沿折线的等宽带（端头垂直切），沿 X 拉伸成封闭薄条。"""
    a = kit.offset_path(path, half_w)
    b = kit.offset_path(path, -half_w)
    kit.prism_x(sb, a + b[::-1], x0, x1, mat)


def _tie_ring(sb, cy, cz, r, tube, x0, x1, seg=12, mat=LG):
    """YZ 面方截面闭合系留环，X 向厚 x0..x1，顶部带安装座。"""
    half = tube * 0.5
    dirs = []
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        dirs.append((math.cos(a), math.sin(a)))
    O0 = [(x0, cy + (r + half) * c, cz + (r + half) * s) for c, s in dirs]
    O1 = [(x1, cy + (r + half) * c, cz + (r + half) * s) for c, s in dirs]
    I0 = [(x0, cy + (r - half) * c, cz + (r - half) * s) for c, s in dirs]
    I1 = [(x1, cy + (r - half) * c, cz + (r - half) * s) for c, s in dirs]
    for i in range(seg):
        j = (i + 1) % seg
        sb.quad(O0[i], O1[i], O1[j], O0[j], mat)
        sb.quad(I1[i], I0[i], I0[j], I1[j], mat)
        sb.quad(O0[j], I0[j], I0[i], O0[i], mat)
        sb.quad(O1[i], I1[i], I1[j], O1[j], mat)
    zt = cz + r + half
    kit.box(sb, x0, x1, cy - 0.052, cy + 0.052, zt - 0.018, zt + 0.060, GU)


def _clamp_y(sb, cx, cz, y0, y1, ro=0.078, ri=0.057):
    """沿 Y 拉伸的八角管箍环。"""
    outer = kit.chamfer_rect(cx - ro, cx + ro, cz - ro, cz + ro, ro * 0.30)
    inner = kit.chamfer_rect(cx - ri, cx + ri, cz - ri, cz + ri, ri * 0.30)
    _ring_y(sb, outer, inner, y0, y1, GU)


def _hatch_x(sb, yc, zc, wy, hz, x_surf=X_SHELL):
    """齐平嵌入式检修盖 | 外框凸 10 mm、盖面凹 5 mm、四周 8 mm 黑缝 | 埋入侧板 2 mm。"""
    w, h = wy * 0.5, hz * 0.5
    e = 0.040
    x0 = x_surf - 0.002
    xf = x_surf + 0.010
    xc = x_surf + 0.0055
    kit.prism_x(sb, [(yc - w - e - 0.0015, zc - h - e - 0.0015), (yc + w + e + 0.0015, zc - h - e - 0.0015),
                     (yc + w + e + 0.0015, zc + h + e + 0.0015), (yc - w - e - 0.0015, zc + h + e + 0.0015)],
                 x_surf - 0.0095, x_surf + 0.0005, BK)
    kit.prism_x(sb, [(yc - w - e, zc + h), (yc + w + e, zc + h),
                     (yc + w + e, zc + h + e), (yc - w - e, zc + h + e)], x0, xf, GU)
    kit.prism_x(sb, [(yc - w - e, zc - h - e), (yc + w + e, zc - h - e),
                     (yc + w + e, zc - h), (yc - w - e, zc - h)], x0, xf, GU)
    kit.prism_x(sb, [(yc - w - e, zc - h - 0.004), (yc - w, zc - h - 0.004),
                     (yc - w, zc + h + 0.004), (yc - w - e, zc + h + 0.004)], x0, xf, GU)
    kit.prism_x(sb, [(yc + w, zc - h - 0.004), (yc + w + e, zc - h - 0.004),
                     (yc + w + e, zc + h + 0.004), (yc + w, zc + h + 0.004)], x0, xf, GU)
    kit.prism_x(sb, [(yc - w + 0.008, zc - h + 0.008), (yc + w - 0.008, zc - h + 0.008),
                     (yc + w - 0.008, zc + h - 0.008), (yc - w + 0.008, zc + h - 0.008)],
                x0, xc, GU)
    kit.cyl_y(sb, xc + 0.006, zc, yc - 0.075, yc + 0.075, 0.015, 10, LG)
    for yy in (yc - 0.075, yc + 0.075):
        kit.box(sb, xc - 0.002, xc + 0.014, yy - 0.012, yy + 0.012, zc - 0.018, zc + 0.018, LG)
    for yy in (yc - w + 0.040, yc + w - 0.040):
        kit.cyl_x(sb, yy, zc, xc, xc + 0.012, 0.017, 8, LG)


def _hatch_z(sb, x0, x1, y0, y1, z_surf):
    """顶部齐平维护舱口盖 | 框凸 20 mm、盖厚 14 mm、8 mm 黑缝 | 嵌进盖板 2 mm。"""
    e = 0.040
    z0 = z_surf - 0.002
    zf = z_surf + 0.020
    zc = z_surf + 0.014
    kit.prism_z(sb, [(x0 - 0.0015, y0 - 0.0015), (x1 + 0.0015, y0 - 0.0015),
                     (x1 + 0.0015, y1 + 0.0015), (x0 - 0.0015, y1 + 0.0015)],
                z_surf - 0.0085, z_surf + 0.0015, BK)
    kit.prism_z(sb, [(x0, y1 - e), (x1, y1 - e), (x1, y1), (x0, y1)], z0, zf, GU)
    kit.prism_z(sb, [(x0, y0), (x1, y0), (x1, y0 + e), (x0, y0 + e)], z0, zf, GU)
    kit.prism_z(sb, [(x0, y0 + e - 0.004), (x0 + e, y0 + e - 0.004), (x0 + e, y1 - e + 0.004), (x0, y1 - e + 0.004)], z0, zf, GU)
    kit.prism_z(sb, [(x1 - e, y0 + e - 0.004), (x1, y0 + e - 0.004), (x1, y1 - e + 0.004), (x1 - e, y1 - e + 0.004)], z0, zf, GU)
    kit.prism_z(sb, [(x0 + e + 0.012, y0 + e + 0.012), (x1 - e - 0.012, y0 + e + 0.012),
                     (x1 - e - 0.012, y1 - e - 0.012), (x0 + e + 0.012, y1 - e - 0.012)],
                z0, zc, GU)
    yc = 0.5 * (y0 + y1)
    for xx in (x0 + 0.20, x1 - 0.20):
        xa, xb = xx - 0.075, xx + 0.075
        upoly = [(xa, zc), (xa, zc + 0.020), (xb, zc + 0.020), (xb, zc),
                 (xb - 0.024, zc), (xb - 0.024, zc + 0.008),
                 (xa + 0.024, zc + 0.008), (xa + 0.024, zc)]
        kit.prism_y(sb, upoly, yc - 0.015, yc + 0.015, LG)
    for xx in (x0 + 0.075, x1 - 0.075):
        for yy in (y0 + 0.075, y1 - 0.075):
            kit.cyl_z(sb, xx, yy, zc, zc + 0.010, 0.028, 8, LG)


def _hatch_pod(sb, yc, zc, wy, hz):
    """腰舱外立面嵌入式检修盖 | 黑缝底衬 + 14 mm 厚盖板 + 中央锁芯 | 埋入箱体 4 mm。"""
    w, h = wy * 0.5, hz * 0.5
    e = 0.040
    kit.prism_x(sb, [(yc - w - e, zc - h - e), (yc + w + e, zc - h - e),
                     (yc + w + e, zc + h + e), (yc - w - e, zc + h + e)],
                 POD_X1 - 0.014, POD_X1 + 0.0005, BK)
    kit.prism_x(sb, [(yc - w, zc - h), (yc + w, zc - h),
                     (yc + w, zc + h), (yc - w, zc + h)],
                POD_X1 - 0.004, POD_X1 + 0.010, GU)
    xc = POD_X1 + 0.010
    kit.cyl_y(sb, xc - 0.002, zc, yc - 0.070, yc + 0.070, 0.013, 10, LG)


def _handle_slot(sb, yc, zc, x_surf=POD_X1):
    """外立面下沿拉手槽 | 框凸 20 mm、槽底黑衬、LG 横杆凹于框面 | 焊在货舱外立面。"""
    x0, xf = x_surf - 0.002, x_surf + 0.020
    kit.prism_x(sb, [(yc - 0.2315, zc - 0.1115), (yc + 0.2315, zc - 0.1115),
                     (yc + 0.2315, zc + 0.1115), (yc - 0.2315, zc + 0.1115)],
                x_surf - 0.0185, x_surf + 0.0015, BK)
    kit.prism_x(sb, [(yc - 0.290, zc + 0.110), (yc + 0.290, zc + 0.110),
                     (yc + 0.290, zc + 0.160), (yc - 0.290, zc + 0.160)], x0, xf, GU)
    kit.prism_x(sb, [(yc - 0.290, zc - 0.160), (yc + 0.290, zc - 0.160),
                     (yc + 0.290, zc - 0.110), (yc - 0.290, zc - 0.110)], x0, xf, GU)
    kit.prism_x(sb, [(yc - 0.290, zc - 0.114), (yc - 0.230, zc - 0.114),
                     (yc - 0.230, zc + 0.114), (yc - 0.290, zc + 0.114)], x0, xf, GU)
    kit.prism_x(sb, [(yc + 0.230, zc - 0.114), (yc + 0.290, zc - 0.114),
                     (yc + 0.290, zc + 0.114), (yc + 0.230, zc + 0.114)], x0, xf, GU)
    kit.cyl_y(sb, x_surf + 0.006, zc, yc - 0.160, yc + 0.160, 0.014, 10, LG)
    for yy in (yc - 0.160, yc + 0.160):
        kit.prism_y(sb, [(x_surf + 0.0015, zc - 0.030), (x_surf + 0.018, zc - 0.030),
                         (x_surf + 0.018, zc + 0.030), (x_surf + 0.0015, zc + 0.030)],
                    yy - 0.012, yy + 0.012, LG)


# ================================================================ 1. 前框模块（独立分体）
def build_front(col):
    """DUC 竖框外壳独立成件：Z -2.55..2.85，带 0.20 顶角倒棱；下前缘加承接口罩。"""
    sb = kit.SB()
    prof = [(X_IN, -2.67), (4.42, Z_BODY_BOT), (X_OUT, Z_BODY_BOT),
            (X_OUT, COL_TOP), (7.42, Z_FRAME_TOP), (4.50, Z_FRAME_TOP), (X_IN, COL_TOP)]
    kit.prism_y(sb, prof, Y_FRAME_F, Y_FRAME_B, OR)
    # 下前缘承接口罩 | 托住下层 DUC 进气罩后端（Z=-2.75），完全藏在前框立面之后
    kit.prism_y(sb, kit.chamfer_rect(X_IN, 7.44, -2.88, -2.53, 0.06),
                Y_FRAME_F + 0.01, Y_FRAME_F + 0.39, OR)
    return kit.finish("POD_a1a_front_01", sb, col, bevel=BT["small"], bevel_segments=2)


# ================================================================ 2. 主箱芯体（35° 切角）
def build_shell(col):
    """主箱芯体（侧板面 X=7.59）：上前角 35° 大切角由 polytope_from_planes 切出。"""
    ob = kit.extrude_y("POD_a1a_shell_01", col,
                       kit.chamfer_rect(X_IN, X_SHELL, Z_BODY_BOT, Z_TOP, 0.08),
                       Y_MAIN_F, Y_MAIN_B, OR, bevel=0.0)
    kit.polytope_from_planes(ob, [CH_CUT])
    kit.add_bevel(ob, 0.012, segments=2, angle_deg=30.0)
    return ob


# ================================================================ 3. 主箱凸框 + 中部压筋带
def build_panel(col):
    """侧板四周凸框（侧板内嵌 0.06）+ 中部 5 道压筋；前柱随 35° 平面切出同一斜面。"""
    sb = kit.SB()
    g = 0.004                                # 框体四角 4 mm 三级缝
    kit.box(sb, X_SHELL, X_OUT, Y_PANEL_F + g, Y_PANEL_B, Z_PANEL_HI, Z_TOP, OR)
    kit.box(sb, X_SHELL, X_OUT, Y_PANEL_F + g, Y_PANEL_B, Z_BODY_BOT, Z_PANEL_LO, OR)
    kit.box(sb, X_SHELL, X_OUT, Y_PANEL_B + g, Y_MAIN_B, Z_BODY_BOT, Z_TOP, OR)
    kit.box(sb, X_SHELL, X_OUT, Y_MAIN_F, Y_PANEL_F, Z_BODY_BOT, Z_TOP, OR)
    # 中部 1 条横向压筋带：spec 5 道 / 深 0.04，不加重复百叶
    for zc in RIBS_Z:
        poly = [(X_SHELL - 0.002, zc - 0.048), (X_SHELL + V3["mid_ribs_depth"], zc - 0.024),
                (X_SHELL + V3["mid_ribs_depth"], zc + 0.024), (X_SHELL - 0.002, zc + 0.048)]
        kit.prism_y(sb, poly, RIB_Y0, RIB_Y1, OR)
    ob = kit.finish("POD_a1a_panel_01", sb, col, bevel=0.0)
    kit.polytope_from_planes(ob, [CH_CUT])
    kit.add_bevel(ob, 0.008, segments=2, angle_deg=30.0)
    return ob


# ================================================================ 4. 独立悬挑顶盖
def build_lid(col):
    """独立上层盖板：板厚 0.10，向外悬挑 0.15；下方一级暗缝 0.15（垫梁/舱口在 details）。"""
    sb = kit.SB()
    kit.box(sb, X_IN, X_LID_OUT, Y_PANEL_F, Y_LID_B, Z_LID0, Z_LID1, OR)
    ob = kit.finish("POD_a1a_lid_01", sb, col, bevel=0.0)
    d = 0.030
    kit.polytope_from_planes(ob, [
        ((X_LID_OUT - d, 0.0, Z_LID1 - d), (1.0, 0.0, 1.0)),
        ((0.0, Y_PANEL_F + d, Z_LID1 - d), (0.0, -1.0, 1.0)),
        ((0.0, Y_LID_B - d, Z_LID1 - d), (0.0, 1.0, 1.0)),
    ])
    kit.add_bevel(ob, 0.004, segments=2, angle_deg=40.0)
    return ob


# ================================================================ 4. 2 级底裙
def build_skirt(col):
    """下部 2 级内收台阶：0.15（7.50）/ 0.25（7.40），系留环挂在第一级立面。"""
    sb = kit.SB()
    kit.box(sb, X_IN, X_OUT - V3["skirt_steps"][0], -15.90, Y_LID_B, Z_STEP1, Z_BODY_BOT + 0.02, GU)
    kit.box(sb, X_IN, X_OUT - V3["skirt_steps"][1], -15.85, Y_LID_B - 0.05, Z_BOT, Z_STEP1 + 0.02, GU)
    # 3 道竖向加强肋 | 贴第一级立面 | 均分承力
    for yc in SKID_RIBS_Y:
        kit.prism_y(sb, [(X_OUT - 0.16, Z_STEP1 + 0.01), (X_OUT - 0.12, Z_STEP1 + 0.01),
                         (X_OUT - 0.12, Z_BODY_BOT), (X_OUT - 0.16, Z_BODY_BOT)],
                    yc - 0.045, yc + 0.045, GU)
    # 底部系留环（挂在第一级立面，环体嵌入第二级上方）
    for yc in TIE_YC:
        _tie_ring(sb, yc, -2.68, 0.068, 0.026, X_OUT - 0.155, X_OUT - 0.07)
    return kit.finish("POD_a1a_skirt_01", sb, col, bevel=0.008, bevel_segments=1)


# ================================================================ 5. 主箱细节
def build_details(col):
    sb = kit.SB()
    # 40 mm 二级缝深黑底衬 | 填缝并延伸到前框后上立面（暗腔背板）
    kit.prism_y(sb, kit.chamfer_rect(4.32, X_OUT - 0.29, -2.90, Z_FRAME_TOP - 0.02, 0.02),
                Y_FRAME_B - 0.002, Y_MAIN_F + 0.002, BK)
    # 竖向护条 | 跨在前框后缘与主箱前柱上，压住 40 mm 缝口
    kit.prism_z(sb, kit.chamfer_rect(X_OUT, X_OUT + 0.032, -14.205, -14.055, 0.006),
                -2.52, 2.12, GU)
    # 三级细刻槽 | 13 mm 宽带 + 6 mm 面差，绕侧板上部留白区
    _strip_yz(sb, L_SLOT, 0.0065, X_SHELL - 0.004, X_SHELL + 0.006, BK)
    # 2 处齐平嵌入式快拆检修盖 | 侧板中后 / 中下，靠近板角方便操作
    for (yc, zc) in HATCH_SIDE:
        _hatch_x(sb, yc, zc, 0.42, 0.30)
    # 独立顶盖的 3 道 GU 垫梁 | 跨在主箱顶面与盖板之间，暗缝内可见
    for yc in (-13.20, -11.62, -10.05):
        kit.box(sb, 4.55, 7.50, yc - 0.06, yc + 0.06, Z_TOP - 0.002, Z_LID0 + 0.004, GU)
    # 顶面维护舱口 | 从主箱顶面移到独立盖板顶面
    _hatch_z(sb, HATCH_TOP[0], HATCH_TOP[1], HATCH_TOP[2], HATCH_TOP[3], Z_LID1)
    return kit.finish("POD_a1a_details_01", sb, col, bevel=0.0035, bevel_segments=1)


# ================================================================ 6. DUC 双层竖排进气
def _duct_cup(sb, x0, x1, z0, z1):
    """单只进气罩：外壳壁 + 45° 前唇 + 0.55 m 纯黑深喉（同一封闭流形，无布尔）。"""
    O = kit.chamfer_rect(x0, x1, z0, z1, DUC_C)
    Of = kit.chamfer_rect(x0 + 0.10, x1 - 0.10, z0 + 0.10, z1 - 0.10, 0.30)
    If = kit.chamfer_rect(x0 + 0.21, x1 - 0.21, z0 + 0.21, z1 - 0.21, 0.28)
    Iset = kit.chamfer_rect(x0 + DUC_WALL, x1 - DUC_WALL, z0 + DUC_WALL, z1 - DUC_WALL, 0.26)
    yb, y1, yf = Y_DUC_BACK, Y_DUC_MOUTH + 0.10, Y_DUC_MOUTH
    y1i, yt = yf + 0.09, yf + 0.55
    l0 = [(x, yb, z) for x, z in O]
    l1 = [(x, y1, z) for x, z in O]
    l2 = [(x, yf, z) for x, z in Of]
    sb.tri_cap(l0, GU, "xz")
    _loop_wall(sb, l0, l1, GU)
    _loop_wall(sb, l1, l2, GU)
    m1 = [(x, yf, z) for x, z in If]
    _ring_faces(sb, l2, m1, LG)
    m2 = [(x, y1i, z) for x, z in Iset]
    _loop_wall(sb, m1, m2, LG)
    m3 = [(x, yt, z) for x, z in Iset]
    _loop_wall(sb, m2, m3, BK)
    sb.tri_cap(m3, BK, "xz")


def build_duc(col):
    sb = kit.SB()
    for (z0, z1) in DUC_PORTS:
        _duct_cup(sb, DUC_X0, DUC_X1, z0, z1)
        outer = kit.chamfer_rect(DUC_X0 - 0.055, DUC_X1 + 0.055, z0 - 0.055, z1 + 0.055, 0.43)
        inner = kit.chamfer_rect(DUC_X0 + 0.005, DUC_X1 - 0.005, z0 + 0.005, z1 - 0.005, 0.375)
        _ring_y(sb, outer, inner, -16.02, -15.93, GU)
        o2 = kit.chamfer_rect(DUC_X0 - 0.065, DUC_X1 + 0.065, z0 - 0.045, z1 + 0.045, 0.46)
        i2 = kit.chamfer_rect(DUC_X0 + 0.012, DUC_X1 - 0.012, z0 + 0.012, z1 - 0.012, 0.42)
        _ring_y(sb, o2, i2, -16.44, -16.30, GU)
        for xx, sg in ((DUC_X0, -1.0), (DUC_X1, 1.0)):
            for yy0, yy1 in ((-16.28, -16.16), (-16.10, -15.98)):
                xa, xb = (xx - 0.045, xx + 0.005) if sg < 0 else (xx - 0.005, xx + 0.045)
                kit.prism_y(sb, [(xa, z0 + 0.20), (xb, z0 + 0.20),
                                 (xb, z1 - 0.20), (xa, z1 - 0.20)], yy0, yy1, GU)
        kit.prism_z(sb, [(5.925, -16.575), (6.075, -16.575),
                         (6.075, -16.520), (5.925, -16.520)],
                    z0 + 0.22, z1 - 0.22, LG)
    kit.prism_y(sb, kit.chamfer_rect(4.72, 7.28, -0.36, 0.06, 0.05), -16.54, -15.92, GU)
    for xc in (5.20, 6.00, 6.80):
        kit.prism_y(sb, kit.chamfer_rect(xc - 0.05, xc + 0.05, -0.30, 0.00, 0.015),
                    -16.57, -16.54, GU)
    for (z0, z1) in DUC_PORTS:
        zs = z0 + 0.44, z0 + 0.84, z0 + 1.24
        for zc in zs:
            pts = [(-16.32, zc + 0.012), (-16.02, zc - 0.150),
                   (-16.02, zc - 0.196), (-16.32, zc - 0.034)]
            kit.prism_x(sb, pts, DUC_X0 + 0.24, DUC_X1 - 0.24, GU)
        pts_xy = [(5.94, -16.54), (6.00, -16.57), (6.06, -16.54),
                  (6.06, -16.08), (5.94, -16.08)]
        kit.prism_z(sb, pts_xy, z0 + 0.22, z1 - 0.22, GU)
    return kit.finish("DUC_intake_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 7. 腰舱：3 腹挂货舱 + 2 横向装甲箱（R9a）
def build_waist(col):
    """R9a 腰舱重排：下排 3 个矮壮腹挂货舱（错落下沉，Z -4.25..0.35）+ 上排 2 道横向装甲箱。

    - 货舱四角 45° 切角、底部重工围框脚架、中部横向卡箍（黑槽 + 上下凸筋）、检修盖、拉手槽；
    - 横箱 Y -9.70..-4.35：Z 0.55..1.65 / 1.85..2.95，中间 0.20 m 黑缝 + GU 连接骨；
    - 外表面上下双条装甲板 + 横向深黑工艺槽 + 3 道竖向加强筋；生根面 X=4.275 埋入芯壁 75 mm。
    """
    sb = kit.SB()
    # ---- 下排 3 个矮壮腹挂货舱：错落下沉，探出 08 下沿 0.88 m ----
    for (y0, y1) in Y_PODS:
        yc = 0.5 * (y0 + y1)
        kit.prism_x(sb, kit.chamfer_rect(y0, y1, POD_Z0, POD_Z1, POD_CH), POD_X0, POD_X1, GU)
        # 底部重工围框脚架：单件环绕托框，比舱体宽一级、四角同 45° 切角
        kit.prism_x(sb, kit.chamfer_rect(y0 - 0.05, y1 + 0.05, POD_Z0 - 0.002, POD_FZ, 0.26),
                    4.302, POD_XF, GU)
        # 托框外立面 2 道横向压线（黑槽内衬，凸 4 mm）
        for zc in (-4.10, -3.72):
            kit.box(sb, POD_XF - 0.012, POD_XF + 0.004, y0 + 0.12, y1 - 0.12,
                    zc - 0.030, zc + 0.030, BK)
        # 舱体与底托框之间的深黑分缝（读作独立托框）
        kit.box(sb, POD_X1 - 0.014, POD_X1 + 0.006, y0 + 0.10, y1 - 0.10, -3.60, -3.52, BK)
        # 中部横向卡箍：上下 GU 凸筋夹一条深黑槽
        kit.box(sb, POD_X1 - 0.008, POD_X1 + 0.012, y0 + 0.05, y1 - 0.05,
                BELT_GROOVE[0], BELT_GROOVE[1], BK)
        for (za, zb) in ((BELT_Z0, BELT_GROOVE[0] - 0.003),
                         (BELT_GROOVE[1] + 0.003, BELT_Z1)):
            kit.box(sb, POD_X1 - 0.002, POD_X1 + 0.020, y0 + 0.05, y1 - 0.05, za, zb, GU)
        # 舱体上部横向分模压线
        kit.box(sb, POD_X1 - 0.010, POD_X1 + 0.008, y0 + 0.12, y1 - 0.12, 0.06, -0.04, BK)
        # 外立面检修盖 + 下沿拉手槽
        _hatch_pod(sb, yc, HATCH_Z_POD, 0.62, 0.44)
        _handle_slot(sb, yc, HANDLE_Z, POD_X1)
    # 货舱之间 0.80 / 0.70 大暗缝：深黑内衬背板（缝底读作船体内部暗腔）
    for (ga, gb) in ((Y_PODS[0][1], Y_PODS[1][0]), (Y_PODS[1][1], Y_PODS[2][0])):
        kit.box(sb, 4.32, 6.60, ga + 0.02, gb - 0.02, -4.10, 0.28, BK)
    # 舱 3 尾端重工封框（贴尾面外扩一级）
    kit.prism_x(sb, kit.chamfer_rect(1.148, 1.290, POD_Z0 + 0.02, POD_Z1 - 0.02, 0.03),
                4.305, 6.840, GU)
    # ---- 上排 2 道横向叠放深炭装甲箱 ----
    for (z0, z1) in (BOX_Z_LO, BOX_Z_HI):
        kit.prism_x(sb, kit.chamfer_rect(BOX_Y0, BOX_Y1, z0, z1, 0.18), BLK_ROOT, BOX_X1, GU)
        # 外装甲板分上下两条，中间 0.10 m 深黑横向工艺槽（保持横向长条连续感）
        zc = 0.5 * (z0 + z1)
        kit.box(sb, BOX_X1 - 0.004, BOX_X1 + 0.022, BOX_Y0 + 0.06, BOX_Y1 - 0.06,
                z0 + 0.08, zc - 0.05, GU)
        kit.box(sb, BOX_X1 - 0.004, BOX_X1 + 0.022, BOX_Y0 + 0.06, BOX_Y1 - 0.06,
                zc + 0.05, z1 - 0.08, GU)
        kit.box(sb, BOX_X1 - 0.002, BOX_X1 + 0.020, BOX_Y0 + 0.06, BOX_Y1 - 0.06,
                zc - 0.05, zc + 0.05, BK)
        # 3 道竖向加强筋（跨上下两条装甲板，凸 0.020）
        for yy in BOX_RIBS_Y:
            kit.box(sb, BOX_X1 + 0.020, BOX_X1 + 0.042, yy - 0.085, yy + 0.085,
                    z0 + 0.12, z1 - 0.12, GU)
    # 两横箱之间 0.20 m 大暗缝：深黑背板 + 4 道 GU 竖向连接骨
    kit.box(sb, 4.32, 6.72, BOX_Y0 + 0.03, BOX_Y1 - 0.03,
            BOX_SEAM_Z[0] + 0.005, BOX_SEAM_Z[1] - 0.005, BK)
    for yy in (-9.20, -7.90, -6.60, -5.30):
        kit.prism_y(sb, kit.chamfer_rect(4.36, 6.80, BOX_SEAM_Z[0] - 0.05,
                                         BOX_SEAM_Z[1] + 0.05, 0.05),
                    yy - 0.06, yy + 0.06, GU)
    # 舱顶与下横箱之间 0.20 m 暗缝：深黑背板 + 4 道 GU 连接骨
    kit.box(sb, 4.32, 6.70, -9.62, -4.37, CARGO_SEAM_Z[0] + 0.005, CARGO_SEAM_Z[1] - 0.005, BK)
    for yy in (-9.30, -8.10, -6.90, -5.60):
        kit.prism_y(sb, kit.chamfer_rect(4.36, 6.76, CARGO_SEAM_Z[0] - 0.04,
                                         CARGO_SEAM_Z[1] + 0.05, 0.04),
                    yy - 0.06, yy + 0.06, GU)
    # 重工液压跨接管 | 舱 1/2 之间大暗缝，贴外表面横跨，两端穿进相邻舱体
    kit.cyl_y(sb, 6.915, -1.52, HYD_YC - 0.40, HYD_YC + 0.40, 0.085, 12, LG)
    for (f0, f1) in ((HYD_YC - 0.32, HYD_YC - 0.26), (HYD_YC + 0.26, HYD_YC + 0.32)):
        kit.cyl_y(sb, 6.915, -1.52, f0, f1, 0.115, 12, GU)
    for yb in (HYD_YC - 0.28, HYD_YC + 0.28):
        _clamp_y(sb, 6.915, -1.52, yb - 0.020, yb + 0.020, ro=0.110, ri=0.086)
    return kit.finish("POD_waist_blocks_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 8. 吊架（内收版，挂点冻结）
def build_mounts(col):
    sb = kit.SB()
    KNEE = [(4.30, 3.12), (5.22, 3.12), (5.44, 2.90), (5.16, 2.83),
            (4.52, 2.83), (4.30, 2.64)]
    for y0, y1 in ((-15.80, -15.66), (-15.12, -14.98)):
        kit.prism_y(sb, KNEE, y0, y1, GU)
    RIB = [(4.30, 3.13), (5.55, 3.13), (5.55, 2.98), (5.30, 2.58), (4.62, 2.56), (4.30, 2.23)]
    for y in (-13.55, -12.15, -10.55):
        kit.prism_y(sb, RIB, y - 0.07, y + 0.07, GU)
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.58, 3.08, 3.15, 0.02),
                    y - 0.11, y + 0.11, GU)
    for yc in MOUNT_YC:
        # 顶部横梁（挂点 X/Y 冻结，Z 3.01..3.14）
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.34, 3.01, 3.14, 0.03),
                    yc - 0.34, yc + 0.34, GU)
        # 压在装甲箱顶（Z=2.95）的承力压板，陷 0.03 进箱体
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.50, 2.92, 3.06, 0.03),
                    yc - 0.30, yc + 0.30, GU)
        # 压板与横梁之间的竖向腹板
        kit.prism_y(sb, kit.chamfer_rect(4.86, 5.34, 2.98, 3.05, 0.02),
                    yc - 0.05, yc + 0.05, GU)
    return kit.finish("POD_mounts_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 9. 螺栓
def build_bolts(col):
    sb = kit.SB()
    # 主箱内嵌侧板：上部 3 颗 / 中部 2 颗（避开 L 槽与压筋带）
    for y in (-13.20, -11.90, -10.60):
        _bolt_x(sb, X_SHELL, y, 2.30)
    for y in (-12.90, -10.40):
        _bolt_x(sb, X_SHELL, y, 0.15, af=0.040, rise=0.009)
    # DUC 根部法兰 6 颗
    for z in (-2.25, 0.00, 2.55):
        _bolt_front(sb, 4.46, -15.952, z)
        _bolt_front(sb, 7.49, -15.952, z)
    for x in (5.60, 6.35):
        _bolt_front(sb, x, -16.545, -0.15, af=0.036, rise=0.009)
    for (z0, z1) in DUC_PORTS:
        for x in (5.42, 6.00, 6.58):
            _bolt_front(sb, x, -16.438, z1 + 0.028, af=0.046, rise=0.010)
            _bolt_front(sb, x, -16.438, z0 - 0.028, af=0.046, rise=0.010)
        for x in (4.630, 7.370):
            _bolt_front(sb, x, -16.438, z0 + 0.55, af=0.046, rise=0.010)
            _bolt_front(sb, x, -16.438, z1 - 0.55, af=0.046, rise=0.010)
    # 40 mm 缝口竖向护条 4 颗
    for zc in (-2.05, -0.85, 0.55, 1.90):
        _bolt_x(sb, X_OUT + 0.032, -14.13, zc, af=0.024, rise=0.006)
    # 腹挂货舱卡箍：上下凸筋各 2 颗/舱（朝 +X）
    for (y0, y1) in Y_PODS:
        yc = 0.5 * (y0 + y1)
        for zc in (-1.32, -1.66):
            for yy in (yc - 0.72, yc + 0.72):
                _bolt_x(sb, POD_X1 + 0.020, yy, zc, af=0.024, rise=0.006)
        # 拉手槽 2 颗/舱
        for yy in (yc - 0.255, yc + 0.255):
            _bolt_x(sb, POD_X1 + 0.020, yy, HANDLE_Z, af=0.021, rise=0.005)
        # 外立面检修盖 2 颗/舱
        for yy in (yc - 0.17, yc + 0.17):
            _bolt_x(sb, POD_X1 + 0.011, yy, HATCH_Z_POD, af=0.022, rise=0.006)
    # 底裙第一级立面 2 颗
    for y in (-14.60, -10.10):
        _bolt_x(sb, X_OUT - 0.147, y, -2.67, af=0.036, rise=0.008)
    # 侧板检修盖 2 颗/盖
    for (yc, zc) in HATCH_SIDE:
        for yy in (yc - 0.17, yc + 0.17):
            _bolt_x(sb, X_SHELL + 0.011, yy, zc, af=0.022, rise=0.006)
    # 顶盖维护舱口 4 颗
    for x in (5.66, 6.54):
        for y in (-13.19, -12.61):
            _bolt_z(sb, x, y, Z_LID1 + 0.014, af=0.024, rise=0.007)
    # 顶盖压紧 6 颗（落在 3 道 GU 垫梁上方）
    for y in (-13.18, -11.60, -10.03):
        for x in (5.02, 7.40):
            _bolt_z(sb, x, y, Z_LID1, af=0.026, rise=0.008)
    # 上横箱竖向加强筋：每筋 1 颗（朝 +X）
    for (z0, z1) in (BOX_Z_LO, BOX_Z_HI):
        for yy in BOX_RIBS_Y:
            _bolt_x(sb, BOX_X1 + 0.042, yy, 0.5 * (z0 + z1), af=0.026, rise=0.007)
    # A 形吊架压板 1 颗/侧（朝上，落在压板外端）
    for yc in MOUNT_YC:
        for yy in (yc - 0.22, yc + 0.22):
            _bolt_z(sb, 5.42, yy, 3.06, af=0.024, rise=0.008)
    # 液压管箍 1 颗/箍（朝 +X）
    for yy in (HYD_YC - 0.28, HYD_YC + 0.28):
        _bolt_x(sb, 7.020, yy, -1.52, af=0.022, rise=0.006)
    return kit.finish("POD_bolts_01", sb, col, bevel=0.0, seal=False)


# ================================================================ 自检
def _bb(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return None
    return kit.audit_objects([ob])["bbox"]


def _audit(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    lo, hi = a["bbox"]
    fails = []
    checks = (("min_x", lo[0], 4.20, ">="), ("max_x", hi[0], 7.83, "<="),
              ("min_y", lo[1], -16.75, ">="), ("max_y", hi[1], 1.40, "<="))
    for key, val, lim, op in checks:
        ok = val >= lim - 1e-6 if op == ">=" else val <= lim + 1e-6
        if not ok:
            fails.append("%s %.4f %s %.4f" % (key, val, op, lim))
    out = dict(a)
    out["limits"] = {"min_x": 4.20, "max_x": 7.83, "min_y": -16.75, "max_y": 1.40}
    # 分件 bbox 与硬指标
    bb = {n: _bb(n) for n in names}
    out["bboxes"] = {k: v for k, v in bb.items() if v}
    fbb = bb.get("POD_a1a_front_01")
    sbb = bb.get("POD_a1a_shell_01")
    pbb = bb.get("POD_a1a_panel_01")
    lbb = bb.get("POD_a1a_lid_01")
    wbb = bb.get("POD_waist_blocks_01")
    dbb = bb.get("DUC_intake_01")
    if fbb and sbb:
        seam = sbb[0][1] - fbb[1][1]
        out["duc_split_gap"] = round(seam, 4)
        if abs(seam - V3["duc_split_seam"]) > 1e-3:
            fails.append("前框/主箱缝 %.4f != %.3f" % (seam, V3["duc_split_seam"]))
    if sbb and lbb:
        outer_x = pbb[1][0] if pbb else sbb[1][0]
        out["lid_overhang"] = round(lbb[1][0] - outer_x, 4)
        out["lid_gap"] = round(lbb[0][2] - sbb[1][2], 4)
        if abs((lbb[1][0] - outer_x) - V3["lid_overhang"]) > 2e-3:
            fails.append("顶盖悬挑漂移 %.4f" % (lbb[1][0] - outer_x))
        if abs((lbb[0][2] - sbb[1][2]) - LID_GAP) > 2e-3:
            fails.append("顶盖暗缝漂移 %.4f" % (lbb[0][2] - sbb[1][2]))
    a1a_min_x = min(v[0][0] for k, v in (("front", fbb), ("shell", sbb), ("panel", pbb), ("lid", lbb)) if v)
    out["a1a_min_x"] = round(a1a_min_x, 4)
    if a1a_min_x > 4.31 + 1e-6:
        fails.append("POD_a1a 生根面漂移 min_x %.4f > 4.31" % a1a_min_x)
    if wbb is not None:
        out["waist_min_x"] = round(wbb[0][0], 4)
        if wbb[0][0] > 4.28 + 1e-6:
            fails.append("货舱块生根面漂移 min_x %.4f > 4.28" % wbb[0][0])
        # R9a：货舱底 Z=-4.25、Y>-4.0 区域 max_x <= 6.85（08 内缘 7.0922，零穿模）
        wob = bpy.data.objects.get("POD_waist_blocks_01")
        dg = bpy.context.evaluated_depsgraph_get()
        obe = wob.evaluated_get(dg)
        me = obe.to_mesh()
        mw = obe.matrix_world
        ws = [mw @ v.co for v in me.vertices]
        zlo = min(p.z for p in ws)
        aft = [p.x for p in ws if p.y > -4.0]
        obe.to_mesh_clear()
        out["waist_min_z"] = round(zlo, 4)
        out["waist_max_x_aft"] = round(max(aft), 4) if aft else None
        if abs(zlo - POD_Z0) > 0.05:
            fails.append("腹挂货舱底 min_z %.4f != %.2f±0.05" % (zlo, POD_Z0))
        if not aft or max(aft) > 6.85 + 1e-6:
            fails.append("Y>-4.0 区域 max_x %s > 6.85" % out["waist_max_x_aft"])
    if dbb is not None:
        drift = max(abs(dbb[i][j] - DUC_BBOX_FROZEN[i][j]) for i in range(2) for j in range(3))
        out["duc_bbox_drift"] = round(drift, 6)
        if drift > 2e-4:
            fails.append("DUC bbox 漂移 %.6f" % drift)
    out["pod_lengths"] = [round(y1 - y0, 4) for (y0, y1) in Y_PODS]
    out["pod_gaps"] = [round(Y_PODS[i + 1][0] - Y_PODS[i][1], 4) for i in range(len(Y_PODS) - 1)]
    if a["tris"] > 26000:
        fails.append("tris %d > 26000" % a["tris"])
    # 吊架专项：顶高 <=3.18、外缘 <=5.85、底 >=1.80（v2 门禁保持）
    mob = bpy.data.objects.get("POD_mounts_01")
    if mob is not None:
        ma = kit.audit_objects([mob])
        mlo, mhi = ma["bbox"]
        out["mounts_bbox"] = ma["bbox"]
        if mhi[2] > 3.18 + 1e-6:
            fails.append("mounts max_z %.4f > 3.18" % mhi[2])
        if mhi[0] > 5.85 + 1e-6:
            fails.append("mounts max_x %.4f > 5.85" % mhi[0])
        if mlo[2] < 1.80:
            fails.append("mounts min_z %.4f < 1.80" % mlo[2])
    out["fails"] = fails
    print("DSH_B5_AUDIT " + json.dumps(out, ensure_ascii=False))
    if fails:
        raise RuntimeError("B5 自检越界: " + "; ".join(fails))


# ================================================================ 入口
def build(ctx):
    col = ctx["collection"]
    made = [build_front(col), build_shell(col), build_panel(col), build_lid(col),
            build_skirt(col), build_details(col), build_duc(col), build_waist(col),
            build_mounts(col), build_bolts(col)]
    names = [o.name for o in made]
    _audit(names)
    return names