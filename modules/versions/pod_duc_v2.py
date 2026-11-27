# -*- coding: utf-8 -*-
"""B5 前外挂 A1.A 橙舱 + DUC 双层竖排进气涵道 + 腰部 3 块竖向暗甲货舱（v2）

依据：briefs/B5_pod_duc_v1.md、Design.jpg（3/4 主参考图）、spaceship_3view.jpg、
      docs/BUILD_CONVENTIONS.md §4b/§4e/§4f（小件三层、反同质化、D034 三级缝隙）、
      docs/OVERNIGHT_PLAN_20261127.md 阶段 B2、ship_assembly_v7_oblique.png 实拍检视。

对象（6 件，只建 +X 右舷，镜像由主控做）：
  1 POD_a1a_shell_01   前厚肩领块 + 主侧橙甲段 + 深炭防撞托底梁
  2 POD_a1a_details_01 35 mm 主分缝底衬、5 道横向压筋带、L 型 13 mm 三级刻槽、
                        前后 2 处齐平检修盖、顶部维护舱口盖、托底梁系留环
  3 DUC_intake_01      上下双叠竖向大倒角深炭进气罩 + 外接法兰压环 + 侧颊筋 + 前缘钢条
  4 POD_waist_blocks_01 3 块深炭竖向八角重工箱体（抱箍 / 重工吊装耳座 / 拉手槽 / 防撞护角）
                        + 缝内横梁 / 腹板 / 2 根液压跨接管 + 管箍 + 通长纵梁 + 尾端门式框
  5 POD_mounts_01      2 组前膝撑 + 3 组肩梁承力肋 + 3 组 A 形吊架（全部 X<=5.72 / 顶<=3.15）
  6 POD_bolts_01       沉头六角螺栓（外板 / 压环 / 抱箍 / 托底梁 / 管箍 / 耳座）

装配口径（与 FWD_wedge v5 / MID_08 无可见穿模、零悬空）：
  - 内侧面 X=4.30，比 FWD_core_fwd_01 外壁 X=4.35 埋入 50 mm；外立面 X=7.65。
  - Z 顶部 2.65（肩领块 2.85），在 FWD_shoulder 悬挑肩梁外侧底沿 3.05..3.35 下留暗缝。
  - 底 -3.00（托底梁 -3.05），Y 后端 -4.55（尾端框 -4.48），与 08 前端 -4.25 留 230 mm 暗缝。
  - v2 吊架整体内收：X 4.30..5.72、Z<=3.15，藏在肩梁悬挑暗腔内，不再探出外肩。
"""
import json
import math

import bpy
from mathutils import Vector, Matrix

import spec
from modules import ship_kit as kit

OR, GU, BK, WH, LG, RL = kit.OR, kit.GU, kit.BK, kit.WH, kit.LG, kit.RL
BT = spec.BEVEL_TIERS

# ---------------------------------------------------------------- 规格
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
MOUNT_TOP = 3.15              # 吊架顶高上限（派活单门禁 3.18）
MOUNT_X1 = 5.72               # 吊架外缘上限（派活单门禁 5.85）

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
BEAM_X = (4.30, 4.92)
BEAM_Z = (2.08, 2.42)
REAR_Y = (-4.63, -4.48)

# L 型三级刻槽中心线（YZ 立面，13 mm 宽 / 6 mm 面差）
L_SLOT = [(-12.348, -0.18), (-12.348, 1.90), (-12.16, 2.088), (-10.92, 2.088)]
# 顶部维护舱口盖（主甲段顶面 Z=2.25）
HATCH_TOP = (5.58, 6.62, -13.27, -12.53)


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
    """YZ 面方截面闭合系留环，X 向厚 x0..x1，顶部带安装座（挂在外立面上）。"""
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
    # 安装座：环顶嵌入，压在托底梁外立面
    zt = cz + r + half
    kit.box(sb, x0, x1, cy - 0.052, cy + 0.052, zt - 0.018, zt + 0.060, GU)


def _clamp_y(sb, cx, cz, y0, y1, ro=0.078, ri=0.057):
    """沿 Y 拉伸的八角管箍环。"""
    outer = kit.chamfer_rect(cx - ro, cx + ro, cz - ro, cz + ro, ro * 0.30)
    inner = kit.chamfer_rect(cx - ri, cx + ri, cz - ri, cz + ri, ri * 0.30)
    _ring_y(sb, outer, inner, y0, y1, GU)


def _hatch_x(sb, yc, zc, wy, hz):
    """齐平嵌入式检修盖 | 外框凸 10 mm、盖面凹 5 mm、四周 8 mm 黑缝 | 埋入橙甲 2 mm。"""
    w, h = wy * 0.5, hz * 0.5
    e = 0.040
    x0, xf, xc = 7.648, 7.660, 7.6555
    kit.prism_x(sb, [(yc - w - e - 0.0015, zc - h - e - 0.0015), (yc + w + e + 0.0015, zc - h - e - 0.0015),
                     (yc + w + e + 0.0015, zc + h + e + 0.0015), (yc - w - e - 0.0015, zc + h + e + 0.0015)],
                7.6405, 7.6505, BK)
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
    # 提手：LG 横杆（凹于框面）+ 两端支脚
    kit.cyl_y(sb, xc + 0.006, zc, yc - 0.075, yc + 0.075, 0.015, 10, LG)
    for yy in (yc - 0.075, yc + 0.075):
        kit.box(sb, xc - 0.002, xc + 0.014, yy - 0.012, yy + 0.012, zc - 0.018, zc + 0.018, LG)
    # 两枚锁栓
    for yy in (yc - w + 0.040, yc + w - 0.040):
        kit.cyl_x(sb, yy, zc, xc, xc + 0.012, 0.017, 8, LG)


def _hatch_z(sb, x0, x1, y0, y1):
    """顶部齐平维护舱口盖 | 框凸 20 mm、盖厚 26 mm、8 mm 黑缝 | 嵌进主甲 2 mm。"""
    e = 0.040
    z0, zf, zc = 2.248, 2.270, 2.264
    kit.prism_z(sb, [(x0 - 0.0015, y0 - 0.0015), (x1 + 0.0015, y0 - 0.0015),
                     (x1 + 0.0015, y1 + 0.0015), (x0 - 0.0015, y1 + 0.0015)], 2.2415, 2.2515, BK)
    kit.prism_z(sb, [(x0, y1 - e), (x1, y1 - e), (x1, y1), (x0, y1)], z0, zf, GU)
    kit.prism_z(sb, [(x0, y0), (x1, y0), (x1, y0 + e), (x0, y0 + e)], z0, zf, GU)
    kit.prism_z(sb, [(x0, y0 + e - 0.004), (x0 + e, y0 + e - 0.004), (x0 + e, y1 - e + 0.004), (x0, y1 - e + 0.004)], z0, zf, GU)
    kit.prism_z(sb, [(x1 - e, y0 + e - 0.004), (x1, y0 + e - 0.004), (x1, y1 - e + 0.004), (x1 - e, y1 - e + 0.004)], z0, zf, GU)
    kit.prism_z(sb, [(x0 + e + 0.012, y0 + e + 0.012), (x1 - e - 0.012, y0 + e + 0.012),
                     (x1 - e - 0.012, y1 - e - 0.012), (x0 + e + 0.012, y1 - e - 0.012)],
                z0, zc, GU)
    yc = 0.5 * (y0 + y1)
    # 2 个 LG 提手（整体 U 形棱柱，避免多个盒子共面叠焊）
    for xx in (x0 + 0.20, x1 - 0.20):
        xa, xb = xx - 0.075, xx + 0.075
        upoly = [(xa, zc), (xa, zc + 0.020), (xb, zc + 0.020), (xb, zc),
                 (xb - 0.024, zc), (xb - 0.024, zc + 0.008),
                 (xa + 0.024, zc + 0.008), (xa + 0.024, zc)]
        kit.prism_y(sb, upoly, yc - 0.015, yc + 0.015, LG)
    # 4 个沉头锁点
    for xx in (x0 + 0.075, x1 - 0.075):
        for yy in (y0 + 0.075, y1 - 0.075):
            kit.cyl_z(sb, xx, yy, zc, zc + 0.010, 0.028, 8, LG)


def _handle_slot(sb, yc, zc):
    """外立面下沿拉手槽 | 框凸 22 mm、槽底黑衬、LG 横杆凹于框面 4 mm | 焊在货舱块外立面。"""
    x0, xf = 6.948, 6.974
    kit.prism_x(sb, [(yc - 0.2315, zc - 0.1115), (yc + 0.2315, zc - 0.1115),
                     (yc + 0.2315, zc + 0.1115), (yc - 0.2315, zc + 0.1115)],
                6.9315, 6.9515, BK)
    kit.prism_x(sb, [(yc - 0.290, zc + 0.110), (yc + 0.290, zc + 0.110),
                     (yc + 0.290, zc + 0.160), (yc - 0.290, zc + 0.160)], x0, xf, GU)
    kit.prism_x(sb, [(yc - 0.290, zc - 0.160), (yc + 0.290, zc - 0.160),
                     (yc + 0.290, zc - 0.110), (yc - 0.290, zc - 0.110)], x0, xf, GU)
    kit.prism_x(sb, [(yc - 0.290, zc - 0.114), (yc - 0.230, zc - 0.114),
                     (yc - 0.230, zc + 0.114), (yc - 0.290, zc + 0.114)], x0, xf, GU)
    kit.prism_x(sb, [(yc + 0.230, zc - 0.114), (yc + 0.290, zc - 0.114),
                     (yc + 0.290, zc + 0.114), (yc + 0.230, zc + 0.114)], x0, xf, GU)
    kit.cyl_y(sb, 6.956, zc, yc - 0.160, yc + 0.160, 0.014, 10, LG)
    for yy in (yc - 0.160, yc + 0.160):
        kit.prism_y(sb, [(6.9515, zc - 0.030), (6.972, zc - 0.030),
                         (6.972, zc + 0.030), (6.9515, zc + 0.030)],
                    yy - 0.012, yy + 0.012, LG)


# ================================================================ 1. A1.A 主壳
def build_shell(col):
    sb = kit.SB()
    kit.prism_y(sb, COL_XZ, Y_COL_F, Y_COL_B, OR)
    kit.prism_y(sb, MAIN_XZ, Y_MAIN_F, Y_MAIN_B, OR)
    kit.prism_y(sb, SKID_XZ, -15.90, -9.86, GU)
    ob = kit.finish("POD_a1a_shell_01", sb, col, bevel=0.0)
    kit.add_bevel(ob, BT["small"], segments=2, angle_deg=60.0)
    return ob


# ================================================================ 2. A1.A 细节
def build_details(col):
    sb = kit.SB()
    # 35 mm 主分缝深黑底衬 | 埋入两侧 35 mm，外立面退 90 mm 形成可读暗槽
    kit.prism_y(sb, kit.chamfer_rect(4.36, 7.56, -2.70, 2.42, 0.06),
                -14.185, -14.080, BK)
    # 5 道横向压筋带 | Design.jpg A1.A 标下细密横筋 | 只压中下部，上部留白
    for zc in RIBS_Z:
        poly = [(7.630, zc - 0.048), (7.686, zc - 0.024),
                (7.686, zc + 0.024), (7.630, zc + 0.048)]
        kit.prism_y(sb, poly, -14.02, -9.98, OR)
    # 三级细工艺刻槽 | 13 mm 宽带 + 6 mm 面差，绕上部留白区做 1 竖 + 45°折段 + 1 横段
    _strip_yz(sb, L_SLOT, 0.0065, 7.646, 7.656, BK)
    # 2 处齐平嵌入式快拆检修盖 | 后上角 / 前下角，靠近板角方便操作
    _hatch_x(sb, -10.35, 1.72, 0.42, 0.30)
    _hatch_x(sb, -13.80, -2.16, 0.42, 0.30)
    # 顶部齐平维护舱口盖 | 主甲段中前，避开吊架与肩领台阶
    _hatch_z(sb, *HATCH_TOP)
    # 托底梁 3 道竖向加强肋 | 均分承力 | 贴在梁外立面
    for yc in (-15.15, -13.40, -11.65):
        kit.prism_y(sb, [(7.585, -3.02), (7.625, -3.02), (7.625, -2.66), (7.585, -2.66)],
                    yc - 0.045, yc + 0.045, GU)
    # 底部防撞裙边系留环 | 管厚 26 mm、闭合环 + 安装座 | 挂在托底梁外立面
    for yc in (-15.20, -13.20, -11.20):
        _tie_ring(sb, yc, -2.78, 0.068, 0.026, 7.585, 7.645)
    return kit.finish("POD_a1a_details_01", sb, col, bevel=0.0035, bevel_segments=1)


# ================================================================ 3. DUC 双层竖排进气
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
        # 根部安装法兰 | 每口独立环，压住橙甲 70 mm
        outer = kit.chamfer_rect(DUC_X0 - 0.055, DUC_X1 + 0.055, z0 - 0.055, z1 + 0.055, 0.43)
        inner = kit.chamfer_rect(DUC_X0 + 0.005, DUC_X1 - 0.005, z0 + 0.005, z1 - 0.005, 0.375)
        _ring_y(sb, outer, inner, -16.02, -15.93, GU)
        # 外接厚重法兰压环 | 外扩 65 mm、压住罩壁 12 mm | 带 8 颗沉头螺栓（螺栓在 bolts）
        o2 = kit.chamfer_rect(DUC_X0 - 0.065, DUC_X1 + 0.065, z0 - 0.045, z1 + 0.045, 0.46)
        i2 = kit.chamfer_rect(DUC_X0 + 0.012, DUC_X1 - 0.012, z0 + 0.012, z1 - 0.012, 0.42)
        _ring_y(sb, o2, i2, -16.44, -16.30, GU)

        # 侧颊加强筋 | 每侧 2 条竖肋，包住罩壳外壁 | 后缘藏进压环
        for xx, sg in ((DUC_X0, -1.0), (DUC_X1, 1.0)):
            for yy0, yy1 in ((-16.28, -16.16), (-16.10, -15.98)):
                xa, xb = (xx - 0.045, xx + 0.005) if sg < 0 else (xx - 0.005, xx + 0.045)
                kit.prism_y(sb, [(xa, z0 + 0.20), (xb, z0 + 0.20),
                                 (xb, z1 - 0.20), (xa, z1 - 0.20)], yy0, yy1, GU)
        # 喉腔中分竖隔板前缘亮钢耐磨条 | 包住隔板前棱，凸出两侧 15 mm
        kit.prism_z(sb, [(5.925, -16.575), (6.075, -16.575),
                         (6.075, -16.520), (5.925, -16.520)],
                    z0 + 0.22, z1 - 0.22, LG)
    # 0.40 m 深暗分隔梁 | 两口气动隔离
    kit.prism_y(sb, kit.chamfer_rect(4.72, 7.28, -0.36, 0.06, 0.05), -16.54, -15.92, GU)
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
        pts_xy = [(5.94, -16.54), (6.00, -16.57), (6.06, -16.54),
                  (6.06, -16.08), (5.94, -16.08)]
        kit.prism_z(sb, pts_xy, z0 + 0.22, z1 - 0.22, GU)
    return kit.finish("DUC_intake_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 4. 腰部 3 块暗甲货舱
def build_waist(col):
    sb = kit.SB()
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        # 45° 大切角八角重工箱体
        kit.prism_y(sb, BLK_XZ, y0, y1, GU)
        # 2 道横向加强抱箍筋
        for zc in BELT_Z:
            _ring_xy(sb, 4.275, 6.985, y0 - 0.045, y1 + 0.045,
                     4.325, 6.935, y0 + 0.020, y1 - 0.020,
                     zc - 0.045, zc + 0.045, GU)
        # 底部防撞折边
        kit.prism_y(sb, BLK_LIP_XZ, y0 + 0.04, y1 - 0.04, GU)
        # 顶部重工吊装耳座（每块 2 组）| 底座板 + 双耳板 + 亮钢销轴 | 焊在箱顶
        for yy in (y0 + 0.30, y1 - 0.30):
            kit.prism_y(sb, kit.chamfer_rect(4.94, 5.34, 1.83, 1.90, 0.02),
                        yy - 0.20, yy + 0.20, GU)
            poly = [(5.02, 1.90), (5.24, 1.90), (5.24, 2.08),
                    (5.18, 2.14), (5.02, 2.14)]
            for sy in (-1.0, 1.0):
                yA = yy + sy * 0.088 - 0.018
                yB = yy + sy * 0.088 + 0.018
                kit.prism_y(sb, poly, yA, yB, GU)
            kit.cyl_y(sb, 5.13, 2.01, yy - 0.13, yy + 0.13, 0.032, 14, LG)
        # 外立面下沿嵌入式拉手槽
        _handle_slot(sb, yc, -1.52)
        # 外立面下沿 2 个角部防撞护块 | 贴在 45° 切角面上，前后各一（上角留白，避免顶部反光亮带）
        for ya, yb in ((y0 + 0.02, y0 + 0.30), (y1 - 0.30, y1 - 0.02)):
            kit.prism_y(sb, [(6.687, -2.899), (6.729, -2.941),
                             (6.941, -2.729), (6.899, -2.687)], ya, yb, GU)


    # 缝内横向主梁 | 3 道一级缝各上下双梁
    gaps = [(Y_MAIN_B, Y_BLOCKS[0][0]), (Y_BLOCKS[0][1], Y_BLOCKS[1][0]),
            (Y_BLOCKS[1][1], Y_BLOCKS[2][0])]
    for (ga, gb) in gaps:
        for (z0, z1) in ((-2.62, -2.38), (1.55, 1.80)):
            kit.prism_y(sb, kit.chamfer_rect(4.30, 6.70, z0, z1, 0.025),
                        ga - 0.12, gb + 0.12, GU)
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.05, -2.62, 1.80, 0.03),
                    ga + 0.015, gb - 0.015, BK)

    # 2 根重工液压跨接管 | 分别在两条 300 mm 深缝内、上下错开 | 两端穿进相邻块体
    for (yc, zc) in ((-8.00, 0.55), (-6.20, -1.30)):
        y0, y1 = yc - 0.24, yc + 0.24
        kit.cyl_y(sb, 6.88, zc, y0, y1, 0.075, 12, LG)
        # 两端接头法兰（压在缝口块体棱边）
        for yf0, yf1 in ((yc - 0.160, yc - 0.105), (yc + 0.105, yc + 0.160)):
            kit.cyl_y(sb, 6.88, zc, yf0, yf1, 0.112, 12, GU)
        # 2 个八角管箍（夹在管上，两端法兰承力）
        for yb in (yc - 0.115, yc + 0.115):
            _clamp_y(sb, 6.88, zc, yb - 0.020, yb + 0.020, ro=0.105, ri=0.079)

    # 通长黑色主承力纵梁 | 贴 core 外壁 Z 2.08..2.42
    kit.prism_y(sb, kit.chamfer_rect(BEAM_X[0], BEAM_X[1], BEAM_Z[0], BEAM_Z[1], 0.03),
                -9.88, -4.58, BK)
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        kit.prism_y(sb, kit.chamfer_rect(4.28, 4.94, 2.06, 2.44, 0.025),
                    yc - 0.06, yc + 0.06, GU)
        for yy in (yc - 0.30, yc + 0.30):
            kit.prism_y(sb, kit.chamfer_rect(4.62, 4.90, 1.82, 2.12, 0.03),
                        yy - 0.035, yy + 0.035, GU)
    # 尾端门式框
    _ring_y(sb, kit.chamfer_rect(4.30, 6.80, -2.92, 1.82, 0.05),
            kit.chamfer_rect(4.62, 6.48, -2.62, 1.55, 0.05),
            REAR_Y[0], REAR_Y[1], GU)
    return kit.finish("POD_waist_blocks_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 5. 吊架（内收版）
def build_mounts(col):
    sb = kit.SB()
    # 2 组前膝撑 | 肩领块抗剪肘板：顶面水平预埋垫面，尾部 45° 收刀 | 底边埋入肩领块顶
    KNEE = [(4.30, 3.12), (5.22, 3.12), (5.44, 2.90), (5.16, 2.83),
            (4.52, 2.83), (4.30, 2.64)]
    for y0, y1 in ((-15.80, -15.66), (-15.12, -14.98)):
        kit.prism_y(sb, KNEE, y0, y1, GU)
    # 3 组肩梁承力肋 | 梯形肋 + 顶部铆接垫板，整体藏在肩梁悬挑暗腔内 | 内缘嵌 core 50 mm
    RIB = [(4.30, 3.13), (5.55, 3.13), (5.55, 2.98), (5.30, 2.58), (4.62, 2.56), (4.30, 2.23)]
    for y in (-13.55, -12.15, -10.55):
        kit.prism_y(sb, RIB, y - 0.07, y + 0.07, GU)
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.58, 3.08, 3.15, 0.02),
                    y - 0.11, y + 0.11, GU)
    # 3 组 A 形吊架 | 顶部横担贴 core + 竖腹板连纵梁 + 双斜撑汇交吊住箱体 | 全部 X<=5.72、Z<=3.15
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        kit.prism_y(sb, kit.chamfer_rect(4.30, 5.34, 3.01, 3.14, 0.03),
                    yc - 0.34, yc + 0.34, GU)
        kit.prism_y(sb, kit.chamfer_rect(4.30, 4.66, 2.40, 3.02, 0.025),
                    yc - 0.05, yc + 0.05, GU)
        for yy in (yc - 0.30, yc + 0.30):
            _pad(sb, 5.35, yy, Z_BLK_TOP, sx=0.34, sy=0.28, h=0.05)
            _strut(sb, (5.35, yy, Z_BLK_TOP + 0.04), (5.04, yc, 3.02), 0.12, GU)
    return kit.finish("POD_mounts_01", sb, col, bevel=0.006, bevel_segments=1)


# ================================================================ 6. 螺栓
def build_bolts(col):
    sb = kit.SB()
    for y in (-13.60, -12.00, -10.60):
        _bolt_x(sb, 7.648, y, 2.05)
    for y in (-13.40, -10.80):
        _bolt_x(sb, 7.648, y, -0.24, af=0.040, rise=0.009)
    # DUC 根部法兰 6 颗
    for z in (-2.25, 0.00, 2.55):
        _bolt_front(sb, 4.46, -15.952, z)
        _bolt_front(sb, 7.49, -15.952, z)
    # 分隔梁 2 颗
    for x in (5.60, 6.35):
        _bolt_front(sb, x, -16.545, -0.15, af=0.036, rise=0.009)
    # DUC 外接法兰压环 10 颗/口（上 3 / 下 3 / 左右各 2）
    for (z0, z1) in DUC_PORTS:
        for x in (5.42, 6.00, 6.58):
            _bolt_front(sb, x, -16.438, z1 + 0.028, af=0.046, rise=0.010)
            _bolt_front(sb, x, -16.438, z0 - 0.028, af=0.046, rise=0.010)
        for x in (4.630, 7.370):
            _bolt_front(sb, x, -16.438, z0 + 0.55, af=0.046, rise=0.010)
            _bolt_front(sb, x, -16.438, z1 - 0.55, af=0.046, rise=0.010)
    # 抱箍筋外立面 3 颗 × 6 道
    for (y0, y1) in Y_BLOCKS:
        for zc in BELT_Z:
            for yy in (y0 + 0.35, 0.5 * (y0 + y1), y1 - 0.35):
                _bolt_x(sb, 6.988, yy, zc, af=0.040, rise=0.009)
    # 托底梁 2 颗
    for y in (-15.30, -9.95):
        _bolt_x(sb, 7.596, y, -2.82, af=0.036, rise=0.008)
    # 检修盖 2 颗/盖
    for (yc, zc) in ((-10.35, 1.72), (-13.80, -2.16)):
        for yy in (yc - 0.17, yc + 0.17):
            _bolt_x(sb, 7.661, yy, zc, af=0.022, rise=0.006)
    # 顶舱口 4 颗
    for x in (5.66, 6.54):
        for y in (-13.19, -12.61):
            _bolt_z(sb, x, y, 2.264, af=0.024, rise=0.007)
    # 拉手槽 2 颗/块
    for (y0, y1) in Y_BLOCKS:
        for yy in (0.5 * (y0 + y1) - 0.255, 0.5 * (y0 + y1) + 0.255):
            _bolt_x(sb, 6.974, yy, -1.52, af=0.022, rise=0.006)
    # 箱顶吊装耳座底座 2 颗/组（朝上）
    for (y0, y1) in Y_BLOCKS:
        for yy in (y0 + 0.30, y1 - 0.30):
            for xx in (5.00, 5.28):
                _bolt_z(sb, xx, yy, 1.90, af=0.022, rise=0.006)
    # A 形吊架脚座 1 颗/座（朝上）
    for (y0, y1) in Y_BLOCKS:
        yc = 0.5 * (y0 + y1)
        for yy in (yc - 0.30, yc + 0.30):
            _bolt_z(sb, 5.55, yy, 1.90, af=0.024, rise=0.006)
    # 液压管箍 1 颗/箍（朝 +X）
    for zc in (0.55, -1.30):
        for yy in ((zc == 0.55 and (-8.115, -7.885)) or (-6.315, -6.085)):
            _bolt_x(sb, 6.985, yy, zc, af=0.022, rise=0.006)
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
    # 吊架专项：顶高 <=3.18、外缘 <=5.85（v2 派活单门禁）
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
    made = [build_shell(col), build_details(col), build_duc(col),
            build_waist(col), build_mounts(col), build_bolts(col)]
    names = [o.name for o in made]
    _audit(names)
    return names