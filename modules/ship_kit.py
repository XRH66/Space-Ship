# -*- coding: utf-8 -*-
"""
modules/ship_kit.py —— 全船硬表面构件公共几何原语库（自 08 v13f 沉淀，D020–D025 / D032）

用途：
  为所有新建 modules/mod_*.py 提供经 v13f 验证的稳定网格原语、二维裁剪、恒定截面、
  布尔/平面切角、raycast 贴实与细节生成器，避免每个模块重复拷贝基础几何代码。

注意：
  - 仅做几何原语与通用辅助，不包含任何具体构件的坐标或业务常数。
  - modules/mod_B0_mid08.py 几何保持 v13f 冻结；F1（2026-11-30）起只从本文件引用 find_principled（按节点类型查 BSDF），不引用几何原语。
  - 坐标系约定：1 BU = 1 m；船头 -Y、船尾 +Y、+Z 向上；构件只建 +X 侧（右舷）。
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec

# ============================================================ 1. 材质占位定义（对齐 spec.MATERIAL_ID_MAP）
MATS = ["M_Orange", "M_Gunmetal", "M_Black", "M_White", "M_LabelGrey", "M_RedLamp", "M_Glass", "M_Glass_Canopy", "M_Emissive_Core"]
OR, GU, BK, WH, LG, RL, GL, GLC, EM = 0, 1, 2, 3, 4, 5, 6, 7, 8

MAT_DEF = {
    "M_Orange":        ((0.4793, 0.1170, 0.0360), 0.15, 0.50),
    "M_Gunmetal":      ((0.0580, 0.0580, 0.0660), 0.80, 0.38),
    "M_Black":         ((0.0050, 0.0050, 0.0060), 0.00, 0.90),
    "M_White":         ((0.7800, 0.7700, 0.7400), 0.00, 0.55),
    "M_LabelGrey":     ((0.4400, 0.4400, 0.4600), 1.00, 0.30),
    "M_RedLamp":       ((0.6000, 0.0200, 0.0120), 0.00, 0.40),
    "M_Glass":         ((0.1200, 0.1500, 0.1700), 0.05, 0.06),
    "M_Glass_Canopy":  ((0.1200, 0.1500, 0.1700), 0.05, 0.06),
    "M_Emissive_Core": ((0.1800, 0.5500, 0.7500), 0.00, 0.25),
}

WELD = 0.0015
EDGE_T = 0.02
DECAL_T = spec.STANDARD["decal_t"]


def find_principled(nt):
    """按节点类型找 Principled BSDF（中文 UI 下显示名是「原理化 BSDF」）。"""
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def ensure_mats():
    """返回与 MATS 索引一一对应的 bpy.types.Material 列表（幂等）。"""
    out = []
    for name in MATS:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = find_principled(m.node_tree)
        col, met, rough = MAT_DEF[name]
        alpha_vp = 1.0
        if b:
            b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
            b.inputs["Metallic"].default_value = met
            b.inputs["Roughness"].default_value = rough
            if name == "M_Black":
                for key in ("Specular IOR Level", "Specular"):
                    if key in b.inputs:
                        b.inputs[key].default_value = 0.0
            if name == "M_RedLamp":
                if "Emission Color" in b.inputs:
                    b.inputs["Emission Color"].default_value = (1.0, 0.05, 0.02, 1.0)
                if "Emission Strength" in b.inputs:
                    b.inputs["Emission Strength"].default_value = 4.0
            if name == "M_Emissive_Core":
                if "Emission Color" in b.inputs:
                    b.inputs["Emission Color"].default_value = (0.20, 0.72, 0.95, 1.0)
                if "Emission Strength" in b.inputs:
                    b.inputs["Emission Strength"].default_value = 3.0
            if name in ("M_Glass", "M_Glass_Canopy"):
                for key in ("Transmission Weight", "Transmission"):
                    if key in b.inputs:
                        b.inputs[key].default_value = 0.72
                if "IOR" in b.inputs:
                    b.inputs["IOR"].default_value = 1.48
                if "Alpha" in b.inputs:
                    b.inputs["Alpha"].default_value = 0.36
                alpha_vp = 0.36
        m.diffuse_color = (col[0], col[1], col[2], alpha_vp)
        out.append(m)
    return out


# ============================================================ 2. 二维几何与裁剪（含 D025 clip_path_z）
def area2(lp):
    """二维多边形两倍有向面积。"""
    return sum(
        lp[i][0] * lp[(i + 1) % len(lp)][1] - lp[(i + 1) % len(lp)][0] * lp[i][1]
        for i in range(len(lp))
    )


def ear_clip(P):
    """二维简单多边形耳切三角化，返回顶点索引三元组列表。"""
    n = len(P)
    if n < 3:
        return []
    a2 = area2(P)
    idx = list(range(n)) if a2 > 0 else list(range(n))[::-1]

    def cross(o, a, b):
        return (
            (P[a][0] - P[o][0]) * (P[b][1] - P[o][1])
            - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0])
        )

    def inside(p, a, b, c):
        return cross(p, a, b) > 1e-12 and cross(p, b, c) > 1e-12 and cross(p, c, a) > 1e-12

    out = []
    guard = 0
    while len(idx) > 3 and guard < 8000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0 = idx[k - 1]
            i1 = idx[k]
            i2 = idx[(k + 1) % len(idx)]
            if cross(i0, i1, i2) <= 1e-12:
                continue
            bad = False
            for m in idx:
                if m in (i0, i1, i2):
                    continue
                if inside(m, i0, i1, i2):
                    bad = True
                    break
            if not bad:
                out.append((i0, i1, i2))
                idx.pop(k)
                clipped = True
                break
        if not clipped:
            break
    if len(idx) == 3:
        out.append((idx[0], idx[1], idx[2]))
    return out


def dedupe_poly(P, eps=0.002):
    """移除相邻距离 <= eps 的重复点及首尾重合点。"""
    out = []
    for p in P:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def chamfer_rect(u0, u1, v0, v1, c):
    """45° 切角矩形（逆时针），自动钳制切角不超过短边 40%。"""
    c = min(float(c), abs(u1 - u0) * 0.4, abs(v1 - v0) * 0.4)
    if c <= 1e-6:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [
        (u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c),
        (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c),
    ]


def offset_path(pts, t):
    """开放折线沿 (dz, -dx) 法向偏移 t（内侧斜接，防发散夹角）。"""
    n = len(pts)
    if n < 2:
        return list(pts)
    segs = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dz = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dz) or 1e-9
        segs.append((dz / L, -dx / L))
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            ux, uz = segs[0]
        elif i == n - 1:
            ux, uz = segs[-1]
        else:
            ax, az = segs[i - 1]
            bx, bz = segs[i]
            sx, sz = ax + bx, az + bz
            L = math.hypot(sx, sz)
            if L < 1e-9:
                ux, uz = ax, az
            else:
                ux, uz = sx / L, sz / L
                c = ux * ax + uz * az
                if abs(c) > 1e-6:
                    ux /= c
                    uz /= c
        out.append((p[0] + ux * t, p[1] + uz * t))
    return out


def clip_half_2d(poly, a, b, keep_pos=True):
    """用有向直线 a->b 裁剪二维简单多边形。"""
    nx = -(b[1] - a[1])
    ny = b[0] - a[0]
    out = []
    n = len(poly)
    for i in range(n):
        p = poly[i]
        q = poly[(i + 1) % n]
        dp = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny
        dq = (q[0] - a[0]) * nx + (q[1] - a[1]) * ny
        sp = dp >= 0
        sq = dq >= 0
        if sp == keep_pos:
            out.append(p)
        if sp != sq:
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def clip_z(poly, zmin, zmax):
    """简单多边形按第二坐标（z）在 [zmin, zmax] 裁剪。"""
    def half(pts, keep, cut_v):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ia = keep(a)
            ib = keep(b)
            if ia:
                out.append(a)
            if ia != ib:
                t = (cut_v - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-12 else 0.0
                out.append((a[0] + (b[0] - a[0]) * t, cut_v))
        return out

    p = half(poly, lambda q: q[1] >= zmin - 1e-9, zmin)
    if len(p) < 3:
        return []
    p = half(p, lambda q: q[1] <= zmax + 1e-9, zmax)
    return p if len(p) >= 3 else []


def _seg_dist_pt(p, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ez * ez
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / L2))
    return math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ez * t))


def clip_path_z(pts, lo=None, hi=None):
    """D025 逐段裁剪开放折线：段内插值求交、段外整段丢弃，绝不外推产生折线外点。"""
    if lo is None and hi is None:
        return list(pts)
    out = []
    n = len(pts)
    for i in range(n - 1):
        a = pts[i]
        b = pts[i + 1]
        za = a[1]
        dz = b[1] - za
        t0, t1 = 0.0, 1.0
        if abs(dz) < 1e-12:
            if (lo is not None and za < lo - 1e-9) or (hi is not None and za > hi + 1e-9):
                continue
        else:
            if lo is not None:
                ta = (lo - za) / dz
                if dz > 0:
                    t0 = max(t0, ta)
                else:
                    t1 = min(t1, ta)
            if hi is not None:
                tb = (hi - za) / dz
                if dz > 0:
                    t1 = min(t1, tb)
                else:
                    t0 = max(t0, tb)
            if t0 > t1 + 1e-12:
                continue
        pa = (a[0] + (b[0] - a[0]) * t0, za + dz * t0)
        pb = (a[0] + (b[0] - a[0]) * t1, za + dz * t1)
        if not out or abs(out[-1][0] - pa[0]) > 1e-9 or abs(out[-1][1] - pa[1]) > 1e-9:
            out.append(pa)
        out.append(pb)
    res = []
    for q in out:
        if not res or math.hypot(q[0] - res[-1][0], q[1] - res[-1][1]) > 1e-9:
            res.append(q)
    for q in res:
        if min(_seg_dist_pt(q, pts[k], pts[k + 1]) for k in range(len(pts) - 1)) > 1e-6:
            raise RuntimeError("clip_path_z 产生折线外点: %r" % (q,))
    return res


# ============================================================ 3. 网格收集器 SB 与基础实体原语
class SB:
    """坐标焊接的多壳网格收集器（面带材质槽索引 0..len(MATS)-1）。"""

    def __init__(self):
        self.v = []
        self.key = {}
        self.f = []
        self.fm = []

    def vid(self, p):
        k = (round(float(p[0]), 6), round(float(p[1]), 6), round(float(p[2]), 6))
        i = self.key.get(k)
        if i is None:
            i = len(self.v)
            self.key[k] = i
            self.v.append(k)
        return i

    def face(self, pts, mat):
        ids = []
        for p in pts:
            i = self.vid(p)
            if not ids or ids[-1] != i:
                ids.append(i)
        if len(ids) > 2 and ids[0] == ids[-1]:
            ids.pop()
        if len(ids) >= 3:
            self.f.append(ids)
            self.fm.append(mat)

    def tri_cap(self, pts, mat, plane="xz"):
        if plane == "xz":
            P = [(p[0], p[2]) for p in pts]
        elif plane == "yz":
            P = [(p[1], p[2]) for p in pts]
        else:
            P = [(p[0], p[1]) for p in pts]
        for a, b, c in ear_clip(P):
            self.face([pts[a], pts[b], pts[c]], mat)

    def quad(self, a, b, c, d, mat):
        self.face([a, b, c, d], mat)


def box(sb, x0, x1, y0, y1, z0, z1, mat):
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    sb.face(a[::-1], mat)
    sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(a[i], a[j], b[j], b[i], mat)


def lbox(sb, x0, x1, y0, y1, z0, z1, mat, m4):
    """局部坐标系盒子（通过 4x4 矩阵 m4 变换到世界坐标）。"""
    cs = []
    for zz in (z0, z1):
        for (xx, yy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            cs.append(tuple(m4 @ Vector((xx, yy, zz))))
    a = cs[:4]
    b = cs[4:]
    sb.face(a[::-1], mat)
    sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(a[i], a[j], b[j], b[i], mat)


def lbox2(sb, m4, x0, x1, y0, y1, z0, z1, mat):
    lbox(sb, x0, x1, y0, y1, z0, z1, mat, m4)


def prism_x(sb, pts_yz, x0, x1, mat):
    """(y, z) 多边形沿 X 拉伸成封闭棱柱。"""
    pts_yz = dedupe_poly(pts_yz)
    A = [(x0, y, z) for y, z in pts_yz]
    B = [(x1, y, z) for y, z in pts_yz]
    sb.tri_cap(A, mat, "yz")
    sb.tri_cap(B, mat, "yz")
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def prism_y(sb, pts_xz, y0, y1, mat):
    """(x, z) 多边形沿 Y 拉伸成封闭棱柱。"""
    pts_xz = dedupe_poly(pts_xz)
    A = [(x, y0, z) for x, z in pts_xz]
    B = [(x, y1, z) for x, z in pts_xz]
    sb.tri_cap(A, mat, "xz")
    sb.tri_cap(B, mat, "xz")
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def prism_z(sb, pts_xy, z0, z1, mat):
    """(x, y) 多边形沿 Z 拉伸成封闭棱柱。"""
    pts_xy = dedupe_poly(pts_xy)
    A = [(x, y, z0) for x, y in pts_xy]
    B = [(x, y, z1) for x, y in pts_xy]
    sb.tri_cap(A, mat, "xy")
    sb.tri_cap(B, mat, "xy")
    n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def plate_holes_x(sb, outer_yz, holes_yz, x0, x1, mat):
    """带孔 (y, z) 多边形沿 X 拉伸成闭合板。"""
    hs = [h[::-1] if area2(h) * area2(outer_yz) > 0 else list(h) for h in holes_yz]
    loops = [list(outer_yz)] + hs
    loops_v = [[Vector((q[0], q[1], 0.0)) for q in lp] for lp in loops]
    tris = tessellate_polygon(loops_v)
    flat = [v for lp in loops_v for v in lp]
    for t in tris:
        vs = [flat[q] if isinstance(q, int) else q for q in t]
        A = [(x0, v.x, v.y) for v in vs]
        B = [(x1, v.x, v.y) for v in vs]
        sb.face(B, mat)
        sb.face(A[::-1], mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a2 = lp[i]
            b2 = lp[(i + 1) % n]
            sb.quad((x0, a2[0], a2[1]), (x0, b2[0], b2[1]), (x1, b2[0], b2[1]), (x1, a2[0], a2[1]), mat)


def cyl_x(sb, y, z, x0, x1, r, seg, mat):
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x0, y + r * math.cos(a), z + r * math.sin(a)))
        B.append((x1, y + r * math.cos(a), z + r * math.sin(a)))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def cyl_y(sb, x, z, y0, y1, r, seg, mat):
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x + r * math.cos(a), y0, z + r * math.sin(a)))
        B.append((x + r * math.cos(a), y1, z + r * math.sin(a)))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def cyl_z(sb, x, y, z0, z1, r, seg, mat):
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x + r * math.cos(a), y + r * math.sin(a), z0))
        B.append((x + r * math.cos(a), y + r * math.sin(a), z1))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def lathe_x(sb, y, z, rings, seg, mat):
    """沿 X 的回转体：rings = [(r, x), ...]。"""
    loops = []
    for r, x in rings:
        loops.append([
            (x, y + r * math.cos(2 * math.pi * k / seg), z + r * math.sin(2 * math.pi * k / seg))
            for k in range(seg)
        ])
    sb.face(loops[0][::-1], mat)
    sb.face(loops[-1], mat)
    for a, b in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def revolve_z(sb, m4, prof, seg, mat):
    """把闭合 (r, z) 截面绕局部 Z 轴回转成实体（r > 0）。"""
    loops = []
    for r, z in prof:
        loops.append([
            tuple(m4 @ Vector((r * math.cos(2 * math.pi * k / seg),
                               r * math.sin(2 * math.pi * k / seg), z)))
            for k in range(seg)
        ])
    n = len(loops)
    for i in range(n):
        a = loops[i]
        b = loops[(i + 1) % n]
        for k in range(seg):
            k2 = (k + 1) % seg
            sb.quad(a[k], a[k2], b[k2], b[k], mat)


def hex_head(sb, m4, af, rise, mat):
    r = af * 0.5 / math.cos(math.radians(30.0))
    A, B = [], []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        A.append(tuple(m4 @ Vector((r * math.cos(a), r * math.sin(a), 0.0))))
        B.append(tuple(m4 @ Vector((r * math.cos(a), r * math.sin(a), rise))))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(6):
        j = (k + 1) % 6
        sb.quad(A[k], A[j], B[j], B[k], mat)


def hex_frustum(sb, m4, af, z0, z1, c, mat):
    """六角柱 + 顶 45° 倒棱 c（封闭多面体）。"""
    R = af * 0.5 / math.cos(math.radians(30.0))
    loops = []
    for (r, z) in ((R, z0), (R, z1 - c), (R - c, z1)):
        loops.append([
            tuple(m4 @ Vector((r * math.cos(math.radians(60.0 * k)),
                               r * math.sin(math.radians(60.0 * k)), z)))
            for k in range(6)
        ])
    sb.face(loops[0][::-1], mat)
    sb.face(loops[-1], mat)
    for a, b in zip(loops, loops[1:]):
        for k in range(6):
            k2 = (k + 1) % 6
            sb.quad(a[k], a[k2], b[k2], b[k], mat)


def ring_plate(sb, m4, r0, r1, n0, n1, mat, seg=20):
    loops = []
    for (r, n) in ((r0, n0), (r1, n0), (r1, n1), (r0, n1)):
        loops.append([
            tuple(m4 @ Vector((r * math.cos(2 * math.pi * k / seg),
                               r * math.sin(2 * math.pi * k / seg), n)))
            for k in range(seg)
        ])
    m = len(loops)
    for k in range(m):
        a = loops[k]
        b = loops[(k + 1) % m]
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def local_plate(sb, m4, quads, loops, t0, t1, mat):
    for q in quads:
        A = [tuple(m4 @ Vector((p[0], p[1], t0))) for p in q]
        B = [tuple(m4 @ Vector((p[0], p[1], t1))) for p in q]
        sb.face(A[::-1], mat)
        sb.face(B, mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a = lp[i]
            b = lp[(i + 1) % n]
            sb.quad(
                tuple(m4 @ Vector((a[0], a[1], t0))),
                tuple(m4 @ Vector((b[0], b[1], t0))),
                tuple(m4 @ Vector((b[0], b[1], t1))),
                tuple(m4 @ Vector((a[0], a[1], t1))),
                mat,
            )


def local_plate_z(sb, m4, pts_xy, z0, z1, mat):
    A = [tuple(m4 @ Vector((x, y, z0))) for x, y in pts_xy]
    B = [tuple(m4 @ Vector((x, y, z1))) for x, y in pts_xy]
    sb.face(A, mat)
    sb.face(B[::-1], mat)
    n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def local_prism(sb, m4, pts_xz, y0, y1, mat):
    A = [tuple(m4 @ Vector((x, y0, z))) for x, z in pts_xz]
    B = [tuple(m4 @ Vector((x, y1, z))) for x, z in pts_xz]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def local_prism_x(sb, m4, pts_yz, x0, x1, mat):
    A = [tuple(m4 @ Vector((x0, q[0], q[1]))) for q in pts_yz]
    B = [tuple(m4 @ Vector((x1, q[0], q[1]))) for q in pts_yz]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def cyl_local_x(sb, m4, r, x0, x1, seg, mat):
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append(tuple(m4 @ Vector((x0, r * math.cos(a), r * math.sin(a)))))
        B.append(tuple(m4 @ Vector((x1, r * math.cos(a), r * math.sin(a)))))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


# ============================================================ 4. 通用恒定 XZ 截面对象（D020）
class SectionXZ:
    """沿 Y 恒定的 XZ 截面折线对象，派生面板、法向定位与裁剪路径。

    outer: [(x, z), ...] 按外表面顺时针绕行（使 (-dz, dx) 指向外法向）。
    facets: {facet_name: (i, j), ...}。
    """

    def __init__(self, outer, facets):
        self.outer = [tuple(p) for p in outer]
        self.facets = dict(facets)

    def at(self, facet, u, depth=0.0):
        """facet 上参数 u∈[0,1]，沿内法向退 depth（depth>0 向内），返回 (x, z, nx, nz)。"""
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1e-9
        nx, nz = -dz / L, dx / L
        return (a[0] + dx * u - nx * depth, a[1] + dz * u - nz * depth, nx, nz)

    def z_to_u(self, facet, z):
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        if abs(b[1] - a[1]) < 1e-9:
            return 0.0
        return (z - a[1]) / (b[1] - a[1])

    def x_to_u(self, facet, x):
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        if abs(b[0] - a[0]) < 1e-9:
            return 0.0
        return (x - a[0]) / (b[0] - a[0])

    def offset(self, d):
        return offset_path(self.outer, d)

    def band(self, facet, z0, z1, d0, d1):
        u0 = self.z_to_u(facet, z0)
        u1 = self.z_to_u(facet, z1)
        a = self.at(facet, u0, d0)
        b = self.at(facet, u1, d0)
        c = self.at(facet, u1, d1)
        e = self.at(facet, u0, d1)
        return [(a[0], a[1]), (b[0], b[1]), (c[0], c[1]), (e[0], e[1])]

    def path_of(self, facets, z0=None, z1=None):
        """连续 facet 链 -> 外表面折线，按 z0..z1 用 clip_path_z 裁剪。"""
        idx = []
        for f in facets:
            i, j = self.facets[f]
            if idx and idx[-1] == i:
                idx.append(j)
            else:
                idx = [i, j]
        pts = [self.outer[k] for k in idx]
        if z0 is not None or z1 is not None:
            pts = clip_path_z(pts, z0, z1)
        return pts

    def tangent(self, facet):
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)

    def place_on(self, facet, y, z=None, u=None, depth=0.0):
        """生成面上局部 4x4 矩阵：Z=外法向，X=+Y，Y=Z×X。"""
        uu = self.z_to_u(facet, z) if u is None else u
        x, zz, nx, nz = self.at(facet, uu, depth)
        Z = Vector((nx, 0.0, nz))
        X = Vector((0.0, 1.0, 0.0))
        Y = Z.cross(X)
        m = Matrix((X, Y, Z)).transposed().to_4x4()
        m.translation = Vector((x, y, zz))
        return m


# ============================================================ 5. Blender 对象构建、布尔与平面切（D023）
def add_bevel(ob, w, segments=None, angle_deg=40.0):
    if not w or w <= 0:
        return
    seg = spec.BEVEL_SEGMENTS if segments is None else segments
    b = ob.modifiers.new("BEVEL", "BEVEL")
    b.width = float(w)
    b.segments = int(seg)
    b.limit_method = "ANGLE"
    b.angle_limit = math.radians(angle_deg)
    b.use_clamp_overlap = True
    wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
    wn.keep_sharp = True


def finish(name, sb, col, bevel=0.0, seal=False, bevel_segments=None):
    """由 SB 落地为带材质槽、重算法线（可选补洞与倒角）的 Blender 网格对象。"""
    mats = ensure_mats()
    me = bpy.data.meshes.new(name)
    me.from_pydata(sb.v, [], sb.f)
    if len(me.polygons) != len(sb.f):
        raise RuntimeError("%s: faces %d/%d" % (name, len(me.polygons), len(sb.f)))
    used = sorted(set(sb.fm))
    for g in used:
        me.materials.append(mats[g])
    loc = {g: k for k, g in enumerate(used)}
    for k, p in enumerate(me.polygons):
        p.material_index = loc[sb.fm[k]]
        p.use_smooth = False
    me.validate(verbose=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if seal:
        be = [e for e in bm.edges if len(e.link_faces) == 1]
        if be:
            bmesh.ops.holes_fill(bm, edges=be, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    if bevel and bevel > 0:
        add_bevel(ob, bevel, segments=bevel_segments)
    return ob


def extrude_y(name, col, poly_xz, y0, y1, mat, bevel=0.0, seal=True):
    sb = SB()
    prism_y(sb, dedupe_poly(poly_xz), y0, y1, mat)
    return finish(name, sb, col, bevel=bevel, seal=seal)


def extrude_x(name, col, poly_yz, x0, x1, mat, bevel=0.0, seal=True):
    sb = SB()
    prism_x(sb, dedupe_poly(poly_yz), x0, x1, mat)
    return finish(name, sb, col, bevel=bevel, seal=seal)


def extrude_z(name, col, poly_xy, z0, z1, mat, bevel=0.0, seal=True):
    sb = SB()
    prism_z(sb, dedupe_poly(poly_xy), z0, z1, mat)
    return finish(name, sb, col, bevel=bevel, seal=seal)


def surface_patch(sec, name, col, facets, y0, y1, z0, z1, d0, d1, mat, bevel=0.0, seal=True):
    """沿 SectionXZ 的 facets 链偏移 d0..d1 后沿 Y 拉伸成壳体。"""
    path = sec.path_of(facets, z0, z1)
    a = offset_path(path, d0)
    b = offset_path(path, d1)
    sb = SB()
    prism_y(sb, dedupe_poly(a + b[::-1]), y0, y1, mat)
    return finish(name, sb, col, bevel=bevel, seal=seal)


def union_objects(objs, name):
    """EXACT 布尔合并为单一流形体。"""
    base = objs[0]
    for o in objs[1:]:
        md = base.modifiers.new("U", "BOOLEAN")
        md.operation = "UNION"
        md.solver = "EXACT"
        md.object = o
        bpy.context.view_layer.objects.active = base
        base.select_set(True)
        bpy.ops.object.modifier_apply(modifier=md.name)
        base.select_set(False)
        bpy.data.objects.remove(o, do_unlink=True)
    base.name = name
    base.data.name = name
    bm = bmesh.new()
    bm.from_mesh(base.data)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(base.data)
    bm.free()
    return base


def cut(ob, cutter, remove_cutter=True):
    """EXACT 布尔减（默认删除 cutter，自动清退化边并重算法线）。"""
    md = ob.modifiers.new("CUT", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    md.object = cutter
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)
    if remove_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def intersect_obj(ob, prism, remove_prism=False):
    """EXACT 布尔交（用于剪影裁切）。"""
    md = ob.modifiers.new("CLIP", "BOOLEAN")
    md.operation = "INTERSECT"
    md.solver = "EXACT"
    md.object = prism
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)
    if remove_prism:
        bpy.data.objects.remove(prism, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def chamfer_plane(ob, co, no):
    """D023 平面切角：bisect_plane(clear_outer=True) + holes_fill + 重算法线，保证严格平面。"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=1e-6,
        plane_co=co,
        plane_no=no,
        clear_outer=True,
    )
    be = [e for e in bm.edges if len(e.link_faces) == 1]
    if be:
        bmesh.ops.holes_fill(bm, edges=be, sides=0)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def polytope_from_planes(ob, planes):
    """D040 薄封装：对种子网格连续施加半空间平面切 chamfer_plane(co, no)，末尾清退化并重算法线。"""
    for co, no in planes:
        chamfer_plane(ob, co, no)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def clip_to_poly_x(ob, poly_yz, x0, x1, col):
    """用侧视 (y, z) 剪影沿 X 拉伸的棱柱裁切对象。"""
    pr = extrude_x("_TMP_CLIP_X", col, poly_yz, x0, x1, GU, bevel=0.0, seal=True)
    intersect_obj(ob, pr, remove_prism=True)


def clip_to_poly_z(ob, poly_xy, z0, z1, col):
    """用俯视 (x, y) 剪影沿 Z 拉伸的棱柱裁切对象。"""
    pr = extrude_z("_TMP_CLIP_Z", col, poly_xy, z0, z1, GU, bevel=0.0, seal=True)
    intersect_obj(ob, pr, remove_prism=True)


# ============================================================ 6. Raycast 贴实与自检辅助（D022）
def build_bvh(ob):
    """从对象当前世界坐标网格构建 BVHTree（用于 raycast 贴实）。"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def bvh_overlap_pairs(objs_a, objs_b):
    """D040 网格级 BVH 相交检查：返回 [(name_a, name_b, n_tri_pairs), ...]，仅保留相交数 > 0 的对。"""
    bvhs_a = [(ob.name, build_bvh(ob)) for ob in objs_a if ob.type == "MESH" and len(ob.data.polygons) > 0]
    bvhs_b = [(ob.name, build_bvh(ob)) for ob in objs_b if ob.type == "MESH" and len(ob.data.polygons) > 0]
    hits = []
    for na, ba in bvhs_a:
        for nb, bb in bvhs_b:
            if na == nb:
                continue
            ov = ba.overlap(bb)
            if ov:
                hits.append((na, nb, len(ov)))
    return hits


def raycast_frame(bvh, origin, direction, x_hint=Vector((0.0, 1.0, 0.0)), max_dist=10.0, sink=0.0):
    """沿 direction 向 bvh 射线求交，返回贴面 4x4 矩阵（Z=命中法向，原点下沉 sink），未命中返回 None。"""
    d = Vector(direction).normalized()
    loc, nor, idx, dist = bvh.ray_cast(Vector(origin), d, max_dist)
    if loc is None:
        return None
    Z = nor.normalized()
    xh = Vector(x_hint)
    if abs(Z.dot(xh.normalized())) > 0.98:
        xh = Vector((1.0, 0.0, 0.0))
    X = (xh - Z * xh.dot(Z)).normalized()
    Y = Z.cross(X).normalized()
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = loc - Z * sink
    return m


def audit_objects(objs):
    """轻量几何自检（可由模块返回前直接调用核验）。"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    tot_tris = 0
    tot_nm = 0
    tot_dg = 0
    bad_slots = []
    bb = None
    for ob in objs:
        if ob.type != "MESH":
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        tot_nm += sum(1 for e in bm.edges if len(e.link_faces) != 2)
        tot_dg += sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tot_tris += sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
        if not slots or any(f.material_index >= len(slots) for f in bm.faces):
            bad_slots.append(ob.name)
        mw = obe.matrix_world
        for v in bm.verts:
            p = mw @ v.co
            if bb is None:
                bb = [[p.x, p.y, p.z], [p.x, p.y, p.z]]
            else:
                for i in range(3):
                    bb[0][i] = min(bb[0][i], p[i])
                    bb[1][i] = max(bb[1][i], p[i])
        bm.free()
        obe.to_mesh_clear()
    return {
        "objects": len(objs),
        "tris": tot_tris,
        "nonmanifold": tot_nm,
        "degenerate": tot_dg,
        "bad_slots": bad_slots,
        "bbox": [[round(v, 4) for v in bb[0]], [round(v, 4) for v in bb[1]]] if bb else None,
    }


# ============================================================ 7. 常用细节生成器（D021 / D022）
def gen_round_cap(sb, m4, size, mat):
    d = size["d"]
    hh = size["h"]
    b = min(EDGE_T * 0.4, hh * 0.3)
    hr = size.get("hole", 0.03)
    prof = [(d * 0.5, 0.0), (d * 0.5, hh - b), (d * 0.5 - b, hh), (hr, hh), (hr, 0.0)]
    revolve_z(sb, m4, prof, 24, mat)


def gen_ring_bolt(sb, m4s, size, mat=GU):
    """环心螺栓：垫圈 + 顶 45° 倒棱六角头。"""
    af = size.get("bolt", 0.08) * math.cos(math.radians(30.0))
    z0 = -0.001
    revolve_z(
        sb, m4s @ Matrix.Translation((0.0, 0.0, z0)),
        [(0.012, 0.0), (0.05, 0.0), (0.05, 0.006), (0.012, 0.006)], 24, mat,
    )
    hex_frustum(sb, m4s @ Matrix.Translation((0.0, 0.0, z0 + 0.005)), af, 0.0, 0.035, 0.006, mat)


def gen_ring_decal(sb, m4, size, mat=WH, bolt_mat=GU):
    d = size["d"]
    bw = size["w"]
    r0, r1 = d * 0.5 - bw, d * 0.5
    revolve_z(sb, m4, [(r0, 0.0), (r1, 0.0), (r1, DECAL_T), (r0, DECAL_T)], 28, mat)
    gen_ring_bolt(sb, m4 @ Matrix.Translation((0.0, 0.0, DECAL_T + 0.001)), size, bolt_mat)


def gen_louver(sb, m4, w, h, size, mat=GU):
    n = int(size.get("slats", 5))
    d = size.get("depth", 0.04)
    t = d * 0.28
    step = (h - t) / max(1, n)
    for i in range(n):
        yc = -h * 0.5 + t * 0.5 + i * step
        local_prism(
            sb, m4,
            [(-w * 0.5 + t, 0.0), (w * 0.5 - t, 0.0), (w * 0.5 - t, t * 1.6), (-w * 0.5 + t, t * 1.6)],
            yc - t * 0.5, yc + t * 0.5, mat,
        )


def gen_slot(sb, m4, w, h, mat=BK):
    t = EDGE_T * 0.4
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)


def gen_label(sb, m4, w, h, mat=GU, plate_mat=LG):
    t = EDGE_T * 0.5
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.16, h * 0.16, t, t * 1.8, plate_mat, m4)


def gen_label_framed(sb, m4, w, h, size, mat=LG, plate_mat=WH):
    t = EDGE_T * 0.5
    fw = size.get("frame", 0.03)
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.18, h * 0.18, t, t * 1.8, plate_mat, m4)
    e = WELD * 2.0
    ox0, ox1 = -w * 0.5, w * 0.5
    oy0, oy1 = -h * 0.5, h * 0.5
    for (x0, x1, y0, y1) in (
        (ox0, ox1, oy0, oy0 + fw),
        (ox0, ox1, oy1 - fw, oy1),
        (ox0, ox0 + fw, oy0 + e, oy1 - e),
        (ox1 - fw, ox1, oy0 + e, oy1 - e),
    ):
        lbox(sb, x0, x1, y0, y1, t, t + EDGE_T, mat, m4)
