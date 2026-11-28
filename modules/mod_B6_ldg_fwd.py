# -*- coding: utf-8 -*-
"""B6 LDG_fwd —— 舰首腹下重工起落滑撬与公用机械架 v1

依据：briefs/R8_ldg_fwd_v1.md、spec.LDG_FWD / spec.FWD_CORE_V2 / spec.AUX_POD、
      gate/crops/ldg_fwd_side_crop.png & ldg_fwd_front_crop.png、
      spaceship_structural_diagram.jpg「02. LOWER UTILITY & SENSOR CHIN」。
坐标：1 BU = 1 m；船头 -Y、船尾 +Y、+Z 向上；只建 +X 右舷。

对象（6 件）：
  LDG_core_01        中央深炭公用机匣：主匣 + 前端内凹 5 道重工横肋 + 外侧立柱凹框 + 前上肩 45° 斜切
  LDG_upper_shelf_01 前探公用保险杠台：W 形中央浅槽 + 前缘 45° 倒棱 + 顶面亮钢磨耗带
  LDG_guard_bar_01   U 形重工防撞管架 Ø0.14（1.5D 圆角弯）+ 下横杆 + 竖撑 + 管箍 + 支座
  LDG_skid_01        双平行主滑撬：前着陆脚掌（5 道防滑条）+ 双箱梁 + 3 道横向销轴
  LDG_struts_01      前 45° 箱形斜撑 + 后置双斜连杆 & 亮钢液压活塞缸（两端铰耳销轴）
  LDG_belly_rails_01 腹部双纵向承力滑轨 + 2.5 m 横向加强垫块 + 系留卡座

边界（硬）：
  - 顶部 Z=-3.25 埋入 FWD_core_floor（底面 -3.30）50 mm；腹轨顶 -3.28（20 mm 生根）
  - Y<-9.6 前架严格 X<=2.30；腹轨（含垫块）X<=3.05
  - min_z=-6.10（脚掌防滑条底面）、min_y=-19.50（防撞管架前端）
  - 中轴以 chamfer_plane((0,0,0),(-1,0,0)) 切平封闭，由 build_ship.py 统一镜像
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import spec
from modules import ship_kit as kit

LDG = spec.LDG_FWD
GU, BK, LG = kit.GU, kit.BK, kit.LG

# ---------------------------------------------------------------- 规格
Y_GUARD_TIP = float(LDG["y_guard_tip"])        # -19.50
Y_SKID_FRONT = float(LDG["y_skid_front"])      # -18.35
Y_CORE_FRONT = float(LDG["y_core_front"])      # -16.80
Y_CORE_REAR = float(LDG["y_core_rear"])        # -11.80
Y_SKID_REAR = float(LDG["y_skid_rear"])        # -11.40
Y_STRUT_REAR = float(LDG["y_strut_rear"])      # -9.70
Z_ROOT = float(LDG["z_floor_root"])            # -3.25
Z_SKID_BOT = float(LDG["z_skid_bot"])          # -6.10
X_HALF_MAX = float(LDG["x_half_max"])          # 2.30
SK_X0, SK_X1 = (float(v) for v in LDG["skid_x"])      # 1.15 / 1.95
CO_X0, CO_X1 = (float(v) for v in LDG["core_x"])      # 0.00 / 1.40
CH_X0, CH_X1 = (float(v) for v in LDG["cheek_x"])     # 1.40 / 2.10
SH = LDG["shelf"]
GUARD_D = float(LDG["guard_d"])                # 0.14
GUARD_R = GUARD_D * 0.5
GX = float(LDG["guard_x"])                     # 2.15
BR_Y0, BR_Y1 = (float(v) for v in LDG["belly_rails_y"])
BR_Z0, BR_Z1 = (float(v) for v in LDG["belly_rails_z"])

# ---------------------------------------------------------------- 派生常量
X_C_IN = -0.015                 # 跨中轴 15 mm，交给 chamfer_plane 切平
Z_CORE_BOT = -5.45
Z_RAIL_H = 0.30
Y_RAIL0, Y_RAIL1 = -17.00, Y_SKID_REAR
ZB0, ZB1 = -6.05, -5.82         # 滑轨底面：前 -6.05 微扬至后 -5.82

CORE_FACE_Y0, CORE_FACE_Y1 = -16.86, -16.79     # 前框板（前凸 60 mm）
CORE_PLATE = (0.003, 1.397, -5.447, -3.253)     # 前框板外轮廓（比主匣缩 3 mm）
CORE_HOLE = (0.16, 1.24, -5.14, -3.98)          # 内凹开窗
RIB_ZC = (-5.00, -4.78, -4.56, -4.34, -4.12)    # 5 道重工横肋
RIB_Y0, RIB_Y1 = -16.84, -16.75

CH_Y0, CH_Y1 = -16.65, -11.85
CH_BASE_TOP = -5.28
CH_POST_X0, CH_POST_X1 = 1.90, 2.08
CH_POST_YS = (-16.44, -14.96, -13.48, -12.00)
CH_PANEL_X1 = 1.96

SH_X0, SH_X1 = X_C_IN, float(SH["x1"])
SH_Y0, SH_Y1 = float(SH["y0"]), float(SH["y1"])
SH_Z0, SH_Z1 = float(SH["z0"]), float(SH["z1"])
SH_ZB = -2.91
SH_GX0, SH_GX1 = 0.62, 1.03

U_RAIL0, U_RAIL1 = 1.25, 1.65
U_RAIL2, U_RAIL3 = 2.60, 3.00
BR_PAD_YS = tuple(round(-8.75 + 2.5 * k, 3) for k in range(7))

P_REAR = Vector((1.55, -11.55, -5.85))          # 后连杆下铰点（滑撬后端）
Q_REAR = Vector((1.55, -9.80, -3.42))           # 上铰点（FWD_core_floor 底面下 12 cm）
LN_PLATE_X = ((1.34, 1.40), (1.72, 1.78))
LN_EAR_X = ((1.26, 1.32), (1.80, 1.86))

BEVELS = []


# ================================================================ 0. 公共原语
def _keep_bevel(ob, w, segments=1, angle_deg=45.0):
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _slab_y(sb, x0, x1, y0, y1, zb0, zt0, zb1, zt1, mat):
    """两端截面不同的 Y 向箱体（底面/顶面沿 Y 线性变化，六面均为平面）。"""
    A = [(x0, y0, zb0), (x1, y0, zb0), (x1, y0, zt0), (x0, y0, zt0)]
    B = [(x0, y1, zb1), (x1, y1, zb1), (x1, y1, zt1), (x0, y1, zt1)]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(A[i], A[j], B[j], B[i], mat)


def _plate_holes_y(sb, outer_xz, holes_xz, y0, y1, mat):
    """(x,z) 外环 + 内孔沿 Y 拉伸成闭合带孔板（同 kit.plate_holes_x 的 Y 向版）。"""
    hs = [h[::-1] if kit.area2(h) * kit.area2(outer_xz) > 0 else list(h) for h in holes_xz]
    loops = [list(outer_xz)] + hs
    loops_v = [[Vector((q[0], q[1], 0.0)) for q in lp] for lp in loops]
    tris = tessellate_polygon(loops_v)
    flat = [v for lp in loops_v for v in lp]
    for t in tris:
        vs = [flat[q] if isinstance(q, int) else q for q in t]
        A = [(v.x, y0, v.y) for v in vs]
        B = [(v.x, y1, v.y) for v in vs]
        sb.face(B, mat)
        sb.face(A[::-1], mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a2 = lp[i]
            b2 = lp[(i + 1) % n]
            sb.quad((a2[0], y0, a2[1]), (b2[0], y0, b2[1]),
                    (b2[0], y1, b2[1]), (a2[0], y1, a2[1]), mat)


def _round_path(P, bend_r, step_deg=12.0):
    """折线拐点插真圆弧（半径 bend_r，受相邻段长钳制），返回采样点。"""
    if len(P) < 3:
        return [Vector(p) for p in P]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u1 = b - a
        u2 = c - b
        l1, l2 = u1.length, u2.length
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        u1 /= l1
        u2 /= l2
        ang = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
        if ang < 1e-4:
            out.append(b)
            continue
        t = min(bend_r * math.tan(ang * 0.5), l1 * 0.48, l2 * 0.48)
        R = t / math.tan(ang * 0.5)
        axis = u1.cross(u2)
        if t < 1e-6 or axis.length < 1e-9:
            out.append(b)
            continue
        axis.normalize()
        n = (u2 - u1 * math.cos(ang)).normalized()
        p0 = b - u1 * t
        c0 = p0 + n * R
        v0 = p0 - c0
        steps = max(2, int(math.ceil(math.degrees(ang) / step_deg)))
        for k in range(1, steps + 1):
            m = Matrix.Rotation(ang * k / steps, 3, axis)
            out.append(c0 + m @ v0)
    out.append(P[-1])
    return out


def _tube_path(sb, path, r, seg, mat, bend_r=0.21, step_deg=12.0):
    """3D 圆管：折线真圆弧圆角 + 平行传输截面帧 + 端面封口。"""
    P = [Vector(p) for p in path]
    pts = _round_path(P, bend_r, step_deg)
    clean = []
    for q in pts:
        if not clean or (q - clean[-1]).length > 1e-5:
            clean.append(q)
    if len(clean) < 2:
        return
    T = []
    for i, q in enumerate(clean):
        if i == 0:
            t = clean[1] - q
        elif i == len(clean) - 1:
            t = q - clean[-2]
        else:
            t = clean[i + 1] - clean[i - 1]
        T.append(t.normalized())
    n0 = T[0].cross(Vector((0.0, 0.0, 1.0)))
    if n0.length < 1e-6:
        n0 = T[0].cross(Vector((0.0, 1.0, 0.0)))
    n0.normalize()
    N = [n0]
    for i in range(1, len(clean)):
        axis = T[i - 1].cross(T[i])
        if axis.length < 1e-9:
            n = N[-1].copy()
        else:
            ang = math.atan2(axis.length, T[i - 1].dot(T[i]))
            n = Matrix.Rotation(ang, 3, axis.normalized()) @ N[-1]
        n = (n - T[i] * n.dot(T[i])).normalized()
        N.append(n)
    rings = []
    for i, q in enumerate(clean):
        n = N[i]
        b = T[i].cross(n).normalized()
        rings.append([tuple(q + n * (r * math.cos(2.0 * math.pi * k / seg))
                             + b * (r * math.sin(2.0 * math.pi * k / seg)))
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            sb.quad(a[k], a[j], b[j], b[k], mat)
    sb.face(rings[0][::-1], mat)
    sb.face(rings[-1], mat)


def _strut_box(sb, p0, p1, wx, wy, mat, ext=0.08):
    """两点间方截面杆（局部 Z 沿杆轴，wx 沿全局横轴）。"""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return
    z = d / L
    up = Vector((0.0, 0.0, 1.0))
    if abs(z.dot(up)) > 0.95:
        up = Vector((0.0, 1.0, 0.0))
    x = up.cross(z).normalized()
    y = z.cross(x).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = a
    kit.lbox(sb, -wx * 0.5, wx * 0.5, -wy * 0.5, wy * 0.5, -ext, L + ext, mat, m)


def _link_plate(sb, p0, p1, w, x0, x1, mat, seg=8):
    """两端半圆的胶囊形连杆板（YZ 平面内，沿 X 拉伸）。"""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return
    d /= L
    n = Vector((0.0, -d.z, d.y))
    if n.length < 1e-6:
        n = Vector((1.0, 0.0, 0.0))
    n.normalize()
    R = w * 0.5
    pts = [a + n * R, b + n * R]
    for k in range(1, seg):
        t = math.pi * k / seg
        pts.append(b + d * (R * math.sin(t)) + n * (R * math.cos(t)))
    pts.append(b - n * R)
    pts.append(a - n * R)
    for k in range(1, seg):
        t = math.pi * k / seg
        pts.append(a - d * (R * math.sin(t)) - n * (R * math.cos(t)))
    kit.prism_x(sb, [(p.y, p.z) for p in pts], x0, x1, mat)


def _m_axis(p, n):
    a = Vector(n).normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(a.z) < 0.95 else Vector((0.0, 1.0, 0.0))
    e1 = up.cross(a).normalized()
    e2 = a.cross(e1)
    m = Matrix((e1, e2, a)).transposed().to_4x4()
    m.translation = Vector(p)
    return m


def _bolt(sb, p, n, af=0.075, rise=0.035, mat=LG, sink=0.004):
    """表面螺栓：原点沉入母体 sink，沿 n 立六角头。"""
    p = Vector(p) - Vector(n).normalized() * sink
    kit.hex_head(sb, _m_axis(p, n), af, rise, mat)


def _post_clean(ob, merge=3e-4, dist=5e-4):
    """平面切后统一清点：合并 <0.3 mm 重点、溶解 <0.5 mm 短边、清孤立元素、重算法线。"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=merge)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    bad = [f for f in bm.faces if f.calc_area() < 1e-9]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
        be0 = [e for e in bm.edges if len(e.link_faces) == 1]
        if be0:
            bmesh.ops.holes_fill(bm, edges=be0, sides=0)
    be = [e for e in bm.edges if len(e.link_faces) == 0]
    if be:
        bmesh.ops.delete(bm, geom=be, context="EDGES")
    bv = [v for v in bm.verts if len(v.link_edges) == 0]
    if bv:
        bmesh.ops.delete(bm, geom=bv, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _baked_bevel(ob, w, seg, ang, dist=2e-4):
    """立即烘倒角并清退化（薄件 / 中心线封口角用，避免求值网格残留零面积面）。"""
    if not w:
        return ob
    kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for m in [m for m in list(ob.modifiers) if m.type == "BEVEL"]:
        bpy.ops.object.modifier_apply(modifier=m.name)
    ob.select_set(False)
    _post_clean(ob, merge=1e-4, dist=dist)
    return ob


def _rail_bottom(y):
    return ZB0 + (y - Y_RAIL0) * (ZB1 - ZB0) / (Y_RAIL1 - Y_RAIL0)


def _rail_top(y):
    return _rail_bottom(y) + Z_RAIL_H


# ================================================================ 1. 中央机匣 + 外侧立柱凹框
def _cheek(sb):
    """外侧立柱凹框（X 1.18..2.08）：底梁坐在双滑轨顶 + 顶梁入腹板 + 深炭凹面板。"""
    zb0 = _rail_top(CH_Y0) - 0.008
    zb1 = _rail_top(CH_Y1) - 0.008
    _slab_y(sb, 1.18, 2.04, CH_Y0, CH_Y1, zb0, CH_BASE_TOP, zb1, CH_BASE_TOP, GU)
    kit.box(sb, 1.42, 2.04, CH_Y0, CH_Y1, -3.55, Z_ROOT, GU)           # 顶梁（入腹板 50 mm）
    kit.box(sb, 1.42, CH_PANEL_X1, -16.62, -11.88, -5.32, -3.52, BK)   # 凹面板
    for yc in CH_POST_YS:
        kit.box(sb, CH_POST_X0, CH_POST_X1, yc - 0.11, yc + 0.11, -5.34, -3.53, GU)
    for z0, z1 in ((-4.86, -4.74), (-4.18, -4.06)):
        kit.box(sb, 1.94, 2.065, -16.55, -11.95, z0, z1, GU)
    for yc in CH_POST_YS:
        for zc in (-5.08, -3.82):
            _bolt(sb, (CH_POST_X1, yc, zc), (1.0, 0.0, 0.0), 0.075, 0.030)


def build_core(col):
    sb = kit.SB()
    # 主匣体：顶面 -3.25 埋入腹板 50 mm
    kit.box(sb, X_C_IN, CO_X1, Y_CORE_FRONT, Y_CORE_REAR, Z_CORE_BOT, Z_ROOT, GU)
    # 前端内凹：带孔框板前凸 60 mm，内窗露出主匣前脸（凹 60 mm）
    ox0, ox1, oz0, oz1 = CORE_PLATE
    hx0, hx1, hz0, hz1 = CORE_HOLE
    _plate_holes_y(sb,
                   [(ox0, oz0), (ox1, oz0), (ox1, oz1), (ox0, oz1)],
                   [[(hx0, hz0), (hx1, hz0), (hx1, hz1), (hx0, hz1)]],
                   CORE_FACE_Y0, CORE_FACE_Y1, GU)
    # 5 道横向重工加强肋（凸出凹面 20 mm）
    for zc in RIB_ZC:
        kit.box(sb, 0.17, 1.23, RIB_Y0, RIB_Y1, zc - 0.05, zc + 0.05, GU)
    # 底部深炭龙骨（下缘压到 -5.52）
    kit.box(sb, 0.10, 1.30, -16.62, -11.90, -5.52, -5.42, BK)
    # 前端框板螺栓
    for xx in (0.08, 1.32):
        for zz in (-5.38, -4.70, -4.00):
            _bolt(sb, (xx, CORE_FACE_Y0, zz), (0.0, -1.0, 0.0), 0.075, 0.030)
    _cheek(sb)
    ob = kit.finish("LDG_core_01", sb, col, seal=True)
    # 前上肩 45° 斜切：过 (Y-16.80,Z-3.80)-(Y-16.35,Z-3.25)
    kit.polytope_from_planes(ob, [((0.0, Y_CORE_FRONT, -3.80),
                                   (0.0, -0.70710678, 0.70710678))])
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    _post_clean(ob)
    return _keep_bevel(ob, 0.006, 1, 45.0)


# ================================================================ 2. 前探保险杠台
def build_shelf(col):
    sb = kit.SB()
    prof = [(SH_X0, SH_Z0), (SH_X1, SH_Z0), (SH_X1, SH_Z1),
            (SH_GX1, SH_Z1), (SH_GX1, SH_ZB), (SH_GX0, SH_ZB),
            (SH_GX0, SH_Z1), (SH_X0, SH_Z1)]
    kit.prism_y(sb, prof, SH_Y0, SH_Y1, GU)
    # 4 道底部横肋
    for yc in (-18.35, -17.85, -17.35, -16.95):
        kit.box(sb, 0.04, 1.61, yc - 0.07, yc + 0.07, -3.50, -3.43, GU)
    # 前缘保险杠条（前凸 20 mm）
    kit.box(sb, 0.06, 1.59, -18.83, -18.78, -3.40, -3.05, GU)
    # 顶面亮钢磨耗带（嵌入 20 mm）
    for xa, xb in ((0.12, 0.52), (1.13, 1.53)):
        kit.box(sb, xa, xb, -18.45, -17.40, -2.87, -2.82, LG)
    # 外侧磨耗条
    kit.box(sb, 1.63, 1.67, -18.60, -16.90, -3.30, -3.00, LG)
    for xx in (0.25, 0.55, 1.10, 1.40):
        _bolt(sb, (xx, -18.83, -3.25), (0.0, -1.0, 0.0), 0.060, 0.024)
    ob = kit.finish("LDG_upper_shelf_01", sb, col, seal=True)
    kit.polytope_from_planes(ob, [
        ((0.0, SH_Y0, -3.13), (0.0, -0.70710678, 0.70710678)),    # 前上缘 45°
        ((0.0, SH_Y0, -3.35), (0.0, -0.70710678, -0.70710678)),   # 前下缘 45°
    ])
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    _post_clean(ob)
    return _baked_bevel(ob, 0.008, 1, 45.0)


# ================================================================ 3. U 形防撞管架
def build_guard(col):
    sb = kit.SB()
    bend = 1.5 * GUARD_D
    _tube_path(sb, [(GX, -16.50, -4.90), (GX, -18.50, -4.90),
                    (GX, -19.45, -4.35), (-0.02, -19.45, -4.35)],
               GUARD_R, 18, GU, bend)
    # 下横杆（跨中对称）
    _tube_path(sb, [(-0.02, -18.70, -5.15), (2.06, -18.70, -5.15)], GUARD_R, 16, GU, 0.0)
    # 竖向连接撑杆
    _tube_path(sb, [(2.10, -18.70, -5.19), (2.10, -18.70, -4.77)], 0.055, 12, GU, 0.0)
    # 斜杆上端管箍
    u = Vector((0.0, -0.95, 0.55)).normalized()
    c = Vector((GX, -18.70, -4.784))
    _tube_path(sb, [tuple(c - u * 0.06), tuple(c + u * 0.06)], 0.085, 14, GU, 0.0)
    # 后端支座（抱死管端，生根于外侧立柱）
    kit.box(sb, 2.00, 2.20, -16.62, -16.38, -5.04, -4.76, GU)
    for xx in (2.06, 2.14):
        _bolt(sb, (xx, -16.45, -4.76), (0.0, 0.0, 1.0), 0.070, 0.028)
    # 双滑撬支座（斜撑板 + 管箍）
    fin = [(1.78, -5.66), (2.12, -5.66), (2.12, -4.84), (2.02, -4.84), (1.78, -5.30)]
    for yc in (-17.15, -17.95):
        kit.prism_y(sb, fin, yc - 0.07, yc + 0.07, GU)
        _tube_path(sb, [(GX, yc - 0.09, -4.90), (GX, yc + 0.09, -4.90)], 0.094, 16, GU, 0.0)
        _bolt(sb, (1.86, yc, -5.30), (0.0, -1.0, 0.0), 0.070, 0.026)
    ob = kit.finish("LDG_guard_bar_01", sb, col, seal=True)
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    return _keep_bevel(ob, 0.004, 1, 40.0)


# ================================================================ 4. 双主滑撬
def build_skid(col):
    sb = kit.SB()
    # 双平行箱梁（底面 -6.05 -> -5.82 微扬）
    for x0, x1 in ((SK_X0, 1.50), (1.55, SK_X1)):
        _slab_y(sb, x0, x1, Y_RAIL0, Y_RAIL1,
                _rail_bottom(Y_RAIL0), _rail_top(Y_RAIL0),
                _rail_bottom(Y_RAIL1), _rail_top(Y_RAIL1), GU)
    # 3 道横向连接销轴（随轨底斜率抬升）
    for yc in (-16.30, -14.30, -12.30):
        zc = _rail_bottom(yc) + 0.15
        kit.cyl_x(sb, yc, zc, 1.10, 2.00, 0.045, 12, LG)
        kit.hex_head(sb, _m_axis((1.104, yc, zc), (-1.0, 0.0, 0.0)), 0.10, 0.050, LG)
        kit.hex_head(sb, _m_axis((1.996, yc, zc), (1.0, 0.0, 0.0)), 0.10, 0.050, LG)
    # 前着陆脚掌（四角 45° 倒棱）
    foot = [(1.25, -18.33), (1.85, -18.33), (1.93, -18.25), (1.93, -16.90),
            (1.85, -16.82), (1.25, -16.82), (1.17, -16.90), (1.17, -18.25)]
    kit.prism_z(sb, foot, -6.06, -5.62, GU)
    # 5 道防滑条（最低点 -6.10）
    for yc in (-18.20, -17.89, -17.58, -17.27, -16.96):
        kit.box(sb, SK_X0, SK_X1, yc - 0.11, yc + 0.11, Z_SKID_BOT, -6.00, BK)
    # 脚掌顶承压板 + 前保险杠 + 后端封板
    kit.box(sb, 1.19, 1.91, -18.20, -16.95, -5.64, -5.58, LG)
    kit.box(sb, 1.20, 1.90, -18.37, -18.30, -6.02, -5.66, GU)
    kit.box(sb, 1.14, 1.96, -11.46, -11.38, -5.84, -5.48, GU)
    for xx in (1.35, 1.75):
        _bolt(sb, (xx, -18.37, -5.90), (0.0, -1.0, 0.0), 0.070, 0.028)
    for xx in (1.25, 1.85):
        for zz in (-5.60, -5.72):
            _bolt(sb, (xx, -11.38, zz), (0.0, 1.0, 0.0), 0.070, 0.028)
    ob = kit.finish("LDG_skid_01", sb, col, seal=True)
    return _keep_bevel(ob, 0.010, 1, 45.0)


# ================================================================ 5. 斜撑 + 后置液压连杆
def build_struts(col):
    sb = kit.SB()
    # 前 45° 箱形斜撑（脚掌 -> 机匣前下肩）
    _strut_box(sb, (1.26, -17.75, -5.66), (1.26, -16.72, -4.60), 0.24, 0.26, GU, ext=0.10)
    kit.box(sb, 1.14, 1.46, -17.75, -17.35, -5.66, -5.58, GU)     # 脚掌上安装座
    for xx in (1.19, 1.41):
        for yy in (-17.68, -17.42):
            _bolt(sb, (xx, yy, -5.58), (0.0, 0.0, 1.0), 0.070, 0.028)

    d = (Q_REAR - P_REAR).normalized()
    L = (Q_REAR - P_REAR).length
    # 双斜连杆（胶囊板）+ 两端铰耳销轴
    for x0, x1 in LN_PLATE_X:
        _link_plate(sb, P_REAR, Q_REAR, 0.20, x0, x1, GU)
    for x0, x1 in LN_EAR_X:
        kit.box(sb, x0, x1, -11.74, -11.34, -5.96, -5.44, GU)     # 下铰耳（生根于底梁后端）
        kit.box(sb, x0, x1, -10.00, -9.60, -3.60, -3.34, GU)      # 上铰耳
    # 上铰座（埋入腹板 380 mm）
    kit.box(sb, 1.20, 1.92, -10.06, -9.54, -3.36, -2.92, GU)
    for xx in (1.24, 1.88):
        for yy in (-9.90, -9.68):
            _bolt(sb, (xx, yy, -3.36), (0.0, 0.0, -1.0), 0.070, 0.026)
    # 铰点销轴 + 螺母
    for p in (P_REAR, Q_REAR):
        kit.cyl_x(sb, p.y, p.z, 1.22, 1.90, 0.050, 12, LG)
        kit.hex_head(sb, _m_axis((1.216, p.y, p.z), (-1.0, 0.0, 0.0)), 0.11, 0.055, LG)
        kit.hex_head(sb, _m_axis((1.896, p.y, p.z), (1.0, 0.0, 0.0)), 0.11, 0.055, LG)
        kit.cyl_x(sb, p.y, p.z, 1.33, 1.79, 0.105, 16, GU)        # 铰耳座
    # 亮钢液压活塞缸：缸筒 + 导向套 + 活塞杆 + 油口
    b0 = P_REAR + d * 0.08
    b1 = P_REAR + d * 1.52
    _tube_path(sb, [tuple(b0), tuple(b1)], 0.120, 18, LG, 0.0)
    _tube_path(sb, [tuple(b1 - d * 0.05), tuple(b1 + d * 0.05)], 0.150, 18, GU, 0.0)
    _tube_path(sb, [tuple(P_REAR + d * 1.47), tuple(Q_REAR)], 0.060, 14, LG, 0.0)
    for t in (0.35, 1.25):
        pp = P_REAR + d * t
        _tube_path(sb, [tuple(pp + Vector((0.10, 0.0, 0.0))),
                        tuple(pp + Vector((0.18, 0.0, 0.0)))], 0.035, 10, GU, 0.0)
    ob = kit.finish("LDG_struts_01", sb, col, seal=True)
    return _keep_bevel(ob, 0.006, 1, 45.0)


# ================================================================ 6. 腹部滑轨
def build_belly_rails(col):
    sb = kit.SB()
    for rx0, rx1 in ((U_RAIL0, U_RAIL1), (U_RAIL2, U_RAIL3)):
        prof = kit.chamfer_rect(rx0, rx1, BR_Z0, BR_Z1, 0.035)
        kit.prism_y(sb, prof, BR_Y0, BR_Y1, GU)
        # 2.5 m 一道横向加强垫块
        for yc in BR_PAD_YS:
            kit.box(sb, rx0 - 0.03, rx1 + 0.03, yc - 0.09, yc + 0.09, -3.58, -3.34, GU)
            nx = (rx1 + 0.03, 0.0, 0.0) if rx1 < 2.0 else (rx0 - 0.03, 0.0, 0.0)
            _bolt(sb, (nx[0], yc, -3.46), nx, 0.065, 0.026)
    # 系留卡座（内侧，U 形耳 + 横销）
    for xf in (U_RAIL0, U_RAIL2):
        for yc in (-7.50, -0.50, 5.00):
            kit.box(sb, xf - 0.03, xf + 0.02, yc - 0.16, yc + 0.16, -3.56, -3.34, LG)
            for ya, yb in ((yc - 0.14, yc - 0.09), (yc + 0.09, yc + 0.14)):
                kit.box(sb, xf - 0.12, xf - 0.02, ya, yb, -3.52, -3.38, GU)
            kit.cyl_y(sb, xf - 0.07, -3.45, yc - 0.13, yc + 0.13, 0.022, 10, LG)
    ob = kit.finish("LDG_belly_rails_01", sb, col, seal=True)
    return _keep_bevel(ob, 0.005, 1, 45.0)


# ================================================================ 自检
def _audit(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    boxes = {}
    per = {}
    front_max_x = -1e9
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        mw = obe.matrix_world
        mn = [1e9, 1e9, 1e9]
        mx = [-1e9, -1e9, -1e9]
        for v in me.vertices:
            p = mw @ v.co
            for i in range(3):
                mn[i] = min(mn[i], p[i])
                mx[i] = max(mx[i], p[i])
            if p.y < -9.6 and p.x > front_max_x:
                front_max_x = p.x
        boxes[ob.name] = [[round(v, 3) for v in mn], [round(v, 3) for v in mx]]
        bm = bmesh.new()
        bm.from_mesh(me)
        badf = [f for f in bm.faces if f.calc_area() < 1e-6]
        per[ob.name] = {
            "tris": sum(max(len(f.verts) - 2, 0) for f in bm.faces),
            "nonmanifold": sum(1 for e in bm.edges if len(e.link_faces) != 2),
            "degenerate": len(badf),
            "bad_faces": [[round(v, 3) for v in f.calc_center_median()] + [round(f.calc_area(), 9)]
                          for f in badf[:12]],
        }
        bm.free()
        obe.to_mesh_clear()
    lo, hi = a["bbox"]
    fails = []
    if a["nonmanifold"] != 0:
        fails.append("nonmanifold=%d" % a["nonmanifold"])
    if a["degenerate"] != 0:
        fails.append("degenerate=%d" % a["degenerate"])
    if a["bad_slots"]:
        fails.append("bad_slots=%s" % a["bad_slots"])
    if a["tris"] > 24000:
        fails.append("tris=%d>24000" % a["tris"])
    if abs(lo[2] - Z_SKID_BOT) > 0.05:
        fails.append("min_z=%.4f!=%.2f" % (lo[2], Z_SKID_BOT))
    if hi[2] < -2.90:
        fails.append("max_z=%.4f<-2.90" % hi[2])
    if abs(lo[1] - Y_GUARD_TIP) > 0.10:
        fails.append("min_y=%.4f!=%.2f" % (lo[1], Y_GUARD_TIP))
    if hi[0] > 3.05 + 1e-6:
        fails.append("max_x=%.4f>3.05" % hi[0])
    if front_max_x > X_HALF_MAX + 1e-6:
        fails.append("front_max_x=%.4f>%.2f" % (front_max_x, X_HALF_MAX))
    out = dict(a)
    out.update({"boxes": boxes, "per_object": per, "front_max_x": round(front_max_x, 4),
                "limits": {"min_z": Z_SKID_BOT, "max_z": -2.90, "min_y": Y_GUARD_TIP,
                           "max_x": 3.05, "front_max_x": X_HALF_MAX},
                "fails": fails})
    print("DSH_B6_AUDIT " + json.dumps(out, ensure_ascii=False))
    if fails:
        raise RuntimeError("B6 自检失败: " + "; ".join(fails))


# ================================================================ 入口
def build(ctx):
    col = ctx["collection"]
    BEVELS.clear()
    made = [build_core(col), build_shelf(col), build_guard(col),
            build_skid(col), build_struts(col), build_belly_rails(col)]
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _audit(names)
    return names
