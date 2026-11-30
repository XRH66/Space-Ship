# -*- coding: utf-8 -*-
"""B0 08 侧模块 v12 —— 主控架构：一个 Section + place_on + surface_patch + 全局裁切器

坐标: 船头 -Y, Z 上, 只建 +X 侧。截面沿 Y 恒定（D = mid08_depth(618)），楔形头只靠
clip_to_silhouette 把上斜面/上唇口在 Y_HEAD 前切掉。build_* 里不许出现写死的世界坐标。
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
SKILL = r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts"
if SKILL not in sys.path:
    sys.path.insert(0, SKILL)
import spec
from modules.ship_kit import find_principled

M = spec.MID08
SD = spec.STANDARD
C = spec.CORNER
BT = spec.BEVEL_TIERS
SEG = spec.BEVEL_SEGMENTS
MPX = spec.M_PER_PX

XO = M["x_out"]
T = SD["armor_t"]
SM = SD["seam_main"]
D = spec.mid08_depth(618.0)                 # 恒定壳深（俯视后段）
ZT = M["z_top"]; ZB = M["z_bot"]
ZS = M["shoulder_z"]                        # 肩缝 z（截面肩折点吸附到它）
ZBAND = M["lower_z"]                        # band 缝 z（下折点吸附到它）
ZSTRIPE = M["seam_stripe_z"]                # 竖直带警示缝 z
SHELL_T = M["shell_t"]
LINER_GAP = M["liner_gap"]
LINER_T = M["liner_t"]
RIB_T = M["rib_pitch"]
MOUNT_T = M["mount_pitch"]
LIP_W = M["lip"]
WELD = 0.0015                                # 贴面/搭接的统一让位（不共面，仍在 2 mm 接触内）

Y_EDGE0 = spec.y_of(spec.t_of_px(404.0))
Y_FRONT = spec.y_of(spec.t_of_px(413.0))
Y_REAR = spec.y_of(spec.t_of_px(616.5))
Y_HEAD0 = spec.y_of(spec.t_of_px(418.0))
Y_HEAD1 = spec.y_of(spec.t_of_px(505.0))
Y_RAISE0 = spec.y_of(spec.t_of_px(414.0))
Y_RAISE1 = spec.y_of(spec.t_of_px(503.0))
Y_NECK0 = spec.y_of(spec.t_of_px(613.0))
Y_CAP0 = spec.y_of(spec.t_of_px(637.0))
Y_CAP1 = spec.y_of(spec.t_of_px(666.0))

HATCH_T = (spec.y_of(M["hatch_t"][0]), spec.y_of(M["hatch_t"][1]))
HATCH_Z = (M["hatch_z"][0], M["hatch_z"][1])
DOOR_SINK = 0.02
DOOR_T = 0.04
DOOR_GAP = 0.008
WIN_Z = (spec.front_z(M["hatch_win_px"][3]), spec.front_z(M["hatch_win_px"][1]))
WIN_Y = (spec.y_of(spec.t_of_px(563.0)), spec.y_of(spec.t_of_px(595.0)))

BOLT_IN = 0.10
BOSS_H = M["boss_h"]

# 材质（6 种，主控定名）
MATS = ["M_Orange", "M_Gunmetal", "M_Black", "M_White", "M_LabelGrey", "M_RedLamp"]
OR, GU, BK, WH, LG, RL = 0, 1, 2, 3, 4, 5
MAT_DEF = {
    "M_Orange":     ((0.4793, 0.1170, 0.0360), 0.15, 0.50),
    "M_Gunmetal":   ((0.058, 0.058, 0.066), 0.80, 0.38),
    "M_Black":      ((0.005, 0.005, 0.006), 0.00, 0.90),
    "M_White":      ((0.780, 0.770, 0.740), 0.00, 0.55),
    "M_LabelGrey":  ((0.440, 0.440, 0.460), 1.00, 0.30),
    "M_RedLamp":    ((0.600, 0.020, 0.012), 0.00, 0.40),
}


def _mats():
    out = []
    for name in MATS:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = find_principled(m.node_tree)
        col, met, rough = MAT_DEF[name]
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
        m.diffuse_color = (col[0], col[1], col[2], 1.0)
        out.append(m)
    return out


# ============================================================ 网格小工具
def ear_clip(P):
    n = len(P)
    if n < 3:
        return []
    area = 0.0
    for i in range(n):
        x0, y0 = P[i]
        x1, y1 = P[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    idx = list(range(n)) if area > 0 else list(range(n))[::-1]

    def cross(o, a, b):
        return ((P[a][0] - P[o][0]) * (P[b][1] - P[o][1])
                - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0]))

    def inside(p, a, b, c):
        return cross(p, a, b) > 1e-12 and cross(p, b, c) > 1e-12 and cross(p, c, a) > 1e-12

    out = []
    guard = 0
    while len(idx) > 3 and guard < 8000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0 = idx[k - 1]; i1 = idx[k]; i2 = idx[(k + 1) % len(idx)]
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


class SB:
    "坐标焊接的多壳网格收集器；面带材质索引"

    def __init__(self):
        self.v = []
        self.key = {}
        self.f = []
        self.fm = []

    def vid(self, p):
        k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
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
    "局部盒子：x 沿 +Y_world, y 沿面内切向, z 沿外法向"
    cs = []
    for zz in (z0, z1):
        for (xx, yy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            cs.append(m4 @ Vector((xx, yy, zz)))
    a = cs[:4]; b = cs[4:]
    sb.face(a[::-1], mat)
    sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(a[i], a[j], b[j], b[i], mat)


def prism_y(sb, pts_xz, y0, y1, mat):
    n = len(pts_xz)
    A = [(x, y0, z) for x, z in pts_xz]
    B = [(x, y1, z) for x, z in pts_xz]
    sb.tri_cap(A, mat, "xz")
    sb.tri_cap(B, mat, "xz")
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def plate_y(sb, pts_xz, y, x_n, mat, t=0.004):
    "面内薄板（沿 +X 挤出 t）"
    A = [(x, y - 0, z) for x, z in pts_xz]
    B = [(x + t, y - 0, z) for x, z in pts_xz]
    sb.tri_cap(A, mat, "xz")
    sb.tri_cap(B, mat, "xz")
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def lathe_x(sb, y, z, rings, seg, mat):
    "沿 X 的回转体：rings=[(r, x)]"
    loops = []
    for r, x in rings:
        loops.append([(x, y + r * math.cos(2 * math.pi * k / seg), z + r * math.sin(2 * math.pi * k / seg))
                      for k in range(seg)])
    sb.face(loops[0][::-1], mat)
    sb.face(loops[-1], mat)
    for a, b in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def cyl_y(sb, x, z, y0, y1, r, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x + r * math.cos(a), y0, z + r * math.sin(a)))
        B.append((x + r * math.cos(a), y1, z + r * math.sin(a)))
    sb.face(A[::-1], mat); sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def cyl_x(sb, y, z, x0, x1, r, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x0, y + r * math.cos(a), z + r * math.sin(a)))
        B.append((x1, y + r * math.cos(a), z + r * math.sin(a)))
    sb.face(A[::-1], mat); sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def offset_path(pts, t):
    "开放折线沿 (dz,-dx) 法向偏移 t（内侧顶点斜接）"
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


def clip_z(poly, zmin, zmax):
    "简单多边形按 z 半平面裁剪"
    def half(pts, keep, cut):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]; b = pts[(i + 1) % n]
            ia = keep(a); ib = keep(b)
            if ia:
                out.append(a)
            if ia != ib:
                t = (cut - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-12 else 0.0
                out.append((a[0] + (b[0] - a[0]) * t, cut))
        return out
    p = half(poly, lambda q: q[1] >= zmin - 1e-9, zmin)
    if len(p) < 3:
        return []
    p = half(p, lambda q: q[1] <= zmax + 1e-9, zmax)
    return p if len(p) >= 3 else []


def dedupe_poly(P, eps=0.002):
    out = []
    for p in P:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out
def _seg_dist_pt(p, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ez * ez
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / L2))
    return math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ez * t))


def clip_path_z(pts, lo=None, hi=None):
    "按 z 区间裁剪折线：段内插值求交，段外整段丢弃；返回连续折线（首末 z 等于 hi / lo）"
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
    # 断言：全部落在原折线上
    for q in res:
        if min(_seg_dist_pt(q, pts[k], pts[k + 1]) for k in range(len(pts) - 1)) > 1e-6:
            raise RuntimeError("clip_path_z 产生折线外点: %r" % (q,))
    if hi is not None and max(q[1] for q in pts) > hi + 1e-9 and abs(res[0][1] - hi) > 1e-6:
        raise RuntimeError("clip_path_z 首点 z 不等于 hi")
    if lo is not None and min(q[1] for q in pts) < lo - 1e-9 and abs(res[-1][1] - lo) > 1e-6:
        raise RuntimeError("clip_path_z 末点 z 不等于 lo: lo=%r res=%r pts=%r" % (lo, res, pts))
    return res


# ============================================================ Section（XZ 截面，沿 Y 恒定）
class Section:
    """outer = 自开口上唇口绕外侧到下唇口的外表面折线；facets 给出各面片的点索引"""

    def __init__(self):
        px = M["shell_profile_px"]
        p = [list(q) for q in [(XO - spec.front_frac(a[0]) * D, spec.front_z(a[1])) for a in px]]
        p[2][1] = ZT                 # 顶尖
        p[3] = [XO, ZS]              # 肩折点 = 肩缝
        p[4] = [XO, ZBAND]           # 下折点 = band 缝
        p[5][1] = ZB                 # 下唇口最低
        self.outer = [tuple(q) for q in p]
        self.facets = {"lip_up_end": (0, 1), "lip_up": (1, 2), "slope_up": (2, 3),
                       "face": (3, 4), "slope_lo": (4, 5), "lip_lo": (5, 6), "lip_lo_end": (6, 7)}

    def at(self, facet, u, depth=0.0):
        "facet 上参数 u∈[0,1]，再沿外法向退 depth（depth>0 = 向壳内）"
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

    def offset(self, d):
        "整条外廓沿内法向等距 d（d>0 向壳内）"
        return offset_path(self.outer, d)

    def band(self, facet, z0, z1, d0, d1):
        "facet 上 z0..z1 段、深度 d0..d1 的截面四边形"
        u0 = self.z_to_u(facet, z0)
        u1 = self.z_to_u(facet, z1)
        a = self.at(facet, u0, d0); b = self.at(facet, u1, d0)
        c = self.at(facet, u1, d1); e = self.at(facet, u0, d1)
        return [(a[0], a[1]), (b[0], b[1]), (c[0], c[1]), (e[0], e[1])]

    def _trim(self, pts, lo, hi, at_start):
        a = pts[0] if at_start else pts[-1]
        b = pts[1] if at_start else pts[-2]
        z = a[1]
        if (lo is not None and z < lo - 1e-9) or (hi is not None and z > hi + 1e-9):
            zc = lo if (lo is not None and z < lo) else hi
            t = (zc - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-12 else 0.0
            q = (a[0] + (b[0] - a[0]) * t, zc)
            if at_start:
                pts[0] = q
            else:
                pts[-1] = q
        return pts

    def path_of(self, facets, z0=None, z1=None):
        "连续 facet 链 -> 外表面折线；z0 = 下限、z1 = 上限（None 不限），区间外整段丢弃"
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

    def face_x(self):
        return self.at("face", 0.5, 0.0)[0]

    def facet_at(self, z):
        "按 z 自动判 facet：肩折点以上 slope_up，band 缝以下 slope_lo，其余 face"
        if z >= ZS:
            return "slope_up"
        if z <= ZBAND:
            return "slope_lo"
        return "face"


SEC = Section()


def place_on(facet, y, z, depth=0.0):
    "面上定位：原点在壳面该点，Z=外法向，X=+Y，Y=面内切向（朝 z 增）"
    x, zz, nx, nz = SEC.at(facet, SEC.z_to_u(facet, z), depth)
    Z = Vector((nx, 0.0, nz))
    X = Vector((0.0, 1.0, 0.0))
    Y = Z.cross(X)
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = Vector((x, y, zz))
    return m


def place_at_x(x, y, z):
    "x = 常数的竖直面上定位（Z=+X，X=+Y）"
    m = Matrix(((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))).to_4x4()
    m.translation = Vector((x, y, z))
    return m


def surface_patch(name, col, facets, y0, y1, z0, z1, d0, d1, mat, bevel=0.0, seal=False):
    "跨折线面板：沿 facets 链取折线，深度 d0..d1，沿 Y 拉伸成实体"
    path = SEC.path_of(facets, z0, z1)
    a = offset_path(path, d0)
    b = offset_path(path, d1)
    sb = SB()
    prism_y(sb, dedupe_poly(a + b[::-1]), y0, y1, mat)
    return finish(name, sb, col, bevel, seal)


def extrude(name, col, poly, y0, y1, mat, bevel=0.0):
    sb = SB()
    prism_y(sb, dedupe_poly(poly), y0, y1, mat)
    return finish(name, sb, col, bevel, True)


def finish(name, sb, col, bevel=0.0, seal=False):
    mats = _mats()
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
    bmc = bmesh.new()
    bmc.from_mesh(me)
    bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces)
    bmc.to_mesh(me)
    bmc.free()
    if seal:
        bm = bmesh.new()
        bm.from_mesh(me)
        be = [e for e in bm.edges if len(e.link_faces) == 1]
        if be:
            bmesh.ops.holes_fill(bm, edges=be, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    if bevel > 0:
        b = ob.modifiers.new("BEVEL", "BEVEL")
        b.width = bevel
        b.segments = SEG
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(40.0)
        b.use_clamp_overlap = True
        w = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return ob


def union_objects(objs, name):
    "EXACT 布尔 UNION 成一体的闭合体（不靠合并顶点补洞）"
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(base.data)
    bm.free()
    return base


def cut(ob, cutter):
    "布尔减（cutter 用完即删）"
    md = ob.modifiers.new("CUT", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    md.object = cutter
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def groove_solid(col, facet, zc, y0, y1):
    "沿 Y 通长的梯形刻线挖刀：表面宽 groove_w、深 groove_d、两侧 45°"
    w = SD["groove_w"]; d = SD["groove_d"]
    i, j = SEC.facets[facet]
    a, b = SEC.outer[i], SEC.outer[j]
    tx, tz = SEC.tangent(facet)
    cx, cz, nx, nz = SEC.at(facet, SEC.z_to_u(facet, zc), 0.0)
    hu = w * 0.5
    hb = w * 0.5 - d
    e = WELD
    pts = []
    for (su, sn) in ((-hu, -e), (hu, -e), (hb, d), (-hb, d)):
        pts.append((cx + tx * su - nx * sn, cz + tz * su - nz * sn))
    sb = SB()
    prism_y(sb, pts, y0, y1, OR)
    ob = finish("CUT_groove", sb, col, 0.0, True)
    return ob


# ---------------- 全局裁切器：侧视剪影沿 X 拉伸的棱柱，布尔 INTERSECT
_CLIP = []


def silhouette_prism(col):
    if _CLIP:
        return _CLIP[0]
    poly = [(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["outline_px"]]
    sb = SB()
    prism_x(sb, poly, XO - D - 1.0, XO + 1.0, GU)
    ob = finish("CLIP_prism", sb, col, 0.0, True)
    _CLIP.append(ob)
    return ob


def clip_to_silhouette(ob):
    pr = silhouette_prism(bpy.data.collections[ob.users_collection[0].name])
    md = ob.modifiers.new("CLIP", "BOOLEAN")
    md.operation = "INTERSECT"
    md.solver = "EXACT"
    md.object = pr
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)


# ---------------- Y 布局
RIB_MARGIN = 0.30
_k = max(1, int(round((Y_REAR - Y_FRONT - 2 * RIB_MARGIN) / RIB_T)))
RIBS = [Y_FRONT + RIB_MARGIN + (Y_REAR - Y_FRONT - 2 * RIB_MARGIN) * i / _k for i in range(_k + 1)]
MOUNTS = RIBS[1::2]
YB = spec.y_of(spec.t_of_px(525.0))   # band 竖缝（侧视 x525）
# ============================================================ 派生常数（build_* 里只用名字）
RIB_W = 0.18            # C 形肋沿法向的宽度
RIB_T3 = 0.08           # 肋厚（沿 Y）
STR_T = 0.12            # 纵梁方管边长
STRUT_T = 0.10          # 竖撑方管边长
GUS_T = 0.05            # 三角撑厚
GUS_L = 0.46            # 三角撑水平边长
GUS_D = 1.25            # 三角撑下垂高
LIP_RAIL = 0.10         # 唇口护条边长
STIFF_D = 0.06          # 加强筋厚
MOUNT_R = 0.255
MOUNT_L = 0.40
MOUNT_BORE = 0.05
EDGE_T = 0.02           # 小件倒角/边缘
STRIPE_HB = 0.35        # 警示 V 纹半高
STRIPE_A = 0.12         # V 纹尖角参数
NUM_W_K = 0.62          # 08 字形宽/高
NUM_T_K = 0.16          # 08 笔画粗/高
NUM_GAP_K = 0.12        # 08 两字间距/高
LOCK_R0 = 0.044
LOCK_R1 = 0.056
LOCK_H = 0.0085
LAB_W = 0.42
LAB_H = 0.15
LAB_T = 0.008
BOLT_RISE = 0.012
DECAL_T = SD["decal_t"]
NECK_D = 0.50           # 连接颈内缩
NECK_RIB = 0.06
CAP_RIB = 0.35
LAMP_R = 0.075
LAMP_H = 0.06
CELL_SINK = M["cell_sink"]
CELL_WALL = 0.02
BLADE_W = 0.06


BEVELS = {}
SKIPPED = []
CAP_BVH = []
BAND_TRI = []
BOLTS = []
BOLT_PTS = []
FPS = []


def want_bevel(ob, w):
    if w and w > 0:
        BEVELS[ob.name] = w


def chamfer_plane(ob, co, no):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6,
                           plane_co=co, plane_no=no, clear_outer=True)
    be = [e for e in bm.edges if len(e.link_faces) == 1]
    if be:
        bmesh.ops.holes_fill(bm, edges=be, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def add_bevel(ob, w):
    b = ob.modifiers.new("BEVEL", "BEVEL")
    b.width = w
    b.segments = SEG
    b.limit_method = "ANGLE"
    b.angle_limit = math.radians(40.0)
    b.use_clamp_overlap = True
    wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
    wn.keep_sharp = True


# ============================================================ 外板
def build_shell(col):
    made = []
    y0 = Y_EDGE0 + WELD
    y1 = Y_REAR - WELD
    made.append(extrude("MID_armor_up_01", col,
                        SEC.band("face", ZSTRIPE + SM * 0.5, ZS - SM * 0.5, 0.0, SHELL_T),
                        y0, y1, OR))
    made.append(extrude("MID_armor_mid_01", col,
                        SEC.band("face", ZBAND + SM * 0.5, ZSTRIPE - SM * 0.5, 0.0, SHELL_T),
                        y0, y1, OR))
    made.append(surface_patch("MID_armor_shoulder_01", col, ["lip_up_end", "lip_up", "slope_up"],
                              y0, y1, ZS + SM * 0.5, None, 0.0, SHELL_T, OR, 0.0, True))
    made.append(surface_patch("MID_armor_band_01", col, ["slope_lo", "lip_lo", "lip_lo_end"],
                              y0, YB - SM * 0.5, None, ZBAND - SM * 0.5, 0.0, SHELL_T, OR, 0.0, True))
    made.append(surface_patch("MID_armor_band_02", col, ["slope_lo", "lip_lo", "lip_lo_end"],
                              YB + SM * 0.5, y1, None, ZBAND - SM * 0.5, 0.0, SHELL_T, OR, 0.0, True))
    # 检修门洞：只从 up + shoulder 上开「门板 + 8 mm 缝」，没有别的洞、没有补板
    for ob in (made[0], made[2]):
        cutter = surface_patch("CUT_door", col, ["slope_up", "face"],
                               HATCH_T[0] - DOOR_GAP, HATCH_T[1] + DOOR_GAP,
                               HATCH_Z[0] - DOOR_GAP, HATCH_Z[1] + DOOR_GAP,
                               -DOOR_T, SHELL_T + DOOR_T, OR)
        cut(ob, cutter)
    # band_02 前上角 45° 切角（直角边各 band_seam_jog），切口后放黑色背板
    jog = M["band_seam_jog"]
    y0b = YB + SM * 0.5
    z0b = ZBAND - SM * 0.5
    chamfer_plane(made[4], (0.0, y0b, z0b - jog), (0.0, -0.70710678, 0.70710678))
    BAND_TRI.append([(y0b, z0b), (y0b + jog, z0b), (y0b, z0b - jog)])
    sb = SB()
    m5 = EDGE_T * 2.5
    tri = [(y0b - m5, z0b + m5), (y0b + jog + m5, z0b + m5), (y0b - m5, z0b - jog - m5)]
    dep = 0.02   # 黑背板放在切口浅处：深处会被内衬（shell_t..shell_t+liner_t）挡住
    A = []
    nrm = None
    for (yy, zz) in tri:
        u = SEC.z_to_u("slope_lo", zz)
        x5, z5, nx5, nz5 = SEC.at("slope_lo", u, dep)
        A.append((x5, yy, z5))
        nrm = (nx5, nz5)
    B = [(a[0] + nrm[0] * 0.01, a[1], a[2] + nrm[1] * 0.01) for a in A]
    sb.face(A, BK)
    sb.face(B[::-1], BK)
    for i in range(3):
        j = (i + 1) % 3
        sb.quad(A[i], A[j], B[j], B[i], BK)
    made.append(finish("MID_backplate_01", sb, col, 0.0, True))
    for ob in made:
        clip_to_silhouette(ob)
        want_bevel(ob, 0.0)
    return made


def build_raise(col):
    # 凸起叠板：单一对象，坐在 shoulder 上（底面压进壳面 1.5 mm，不与壳面共面）
    ob = surface_patch("MID_raise_01", col, ["slope_up"], Y_RAISE0, Y_RAISE1,
                       spec.z_of_px(534.0), spec.z_of_px(503.0),
                       -SD["stack1_h"], WELD, OR)
    # 后下角 / 前下角 45° 切角（raise_px 的两个下切角）
    chamfer_plane(ob, (0.0, spec.y_of(spec.t_of_px(503.0)), spec.z_of_px(523.1)),
                  (0.0, 0.70710678, -0.70710678))
    chamfer_plane(ob, (0.0, spec.y_of(spec.t_of_px(418.5)), spec.z_of_px(534.0)),
                  (0.0, -0.70710678, -0.70710678))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    vol = bm.calc_volume(signed=True)
    bm.free()
    if vol <= 0:
        raise RuntimeError("MID_raise_01 切角后体积非正: %r" % vol)
    clip_to_silhouette(ob)
    return ob


def build_hatch(col):
    made = []
    door = surface_patch("MID_hatch_01", col, ["slope_up", "face"], HATCH_T[0], HATCH_T[1],
                         HATCH_Z[0], HATCH_Z[1], DOOR_SINK, DOOR_SINK + DOOR_T, OR, 0.0)
    # 观察窗：门板上开洞，黑玻璃沉到门板背面
    wc = surface_patch("CUT_win", col, ["slope_up"], WIN_Y[0], WIN_Y[1], WIN_Z[0], WIN_Z[1],
                       DOOR_SINK - DOOR_T, DOOR_SINK + DOOR_T * 2, OR)
    cut(door, wc)
    gz0 = DOOR_SINK + DOOR_T + 0.04
    glass = surface_patch("MID_hatch_02", col, ["slope_up"], WIN_Y[0], WIN_Y[1], WIN_Z[0], WIN_Z[1],
                          gz0, gz0 + 0.01, BK)
    # 窗井：4 块侧壁，从门板背面到玻璃前面，内沿与窗口齐
    sbw = SB()
    wl = 0.01
    yc = 0.5 * (WIN_Y[0] + WIN_Y[1])
    zc = 0.5 * (WIN_Z[0] + WIN_Z[1])
    ww = WIN_Y[1] - WIN_Y[0]
    wh = WIN_Z[1] - WIN_Z[0]
    mw = place_on("slope_up", yc, zc, 0.0)
    for (u0, u1, v0, v1) in ((-ww * 0.5, ww * 0.5, wh * 0.5 + WELD, wh * 0.5 + wl),
                             (-ww * 0.5, ww * 0.5, -wh * 0.5 - wl, -wh * 0.5 - WELD),
                             (-ww * 0.5 - wl, -ww * 0.5, -wh * 0.5, wh * 0.5),
                             (ww * 0.5, ww * 0.5 + wl, -wh * 0.5, wh * 0.5)):
        lbox(sbw, u0, u1, v0, v1, -(gz0), -(DOOR_SINK + DOOR_T), GU, mw)
    made.append(finish("MID_hatch_04", sbw, col, 0.0, True))
    # 百叶：沿 Y 通长，节距 0.13，弦 0.07 厚 0.012，45° 外沿朝下
    sbl = SB()
    tz = abs(SEC.tangent("slope_up")[1])
    hsurf = wh / max(1e-6, tz)
    nsl = max(1, int(hsurf / 0.13))
    pitch = hsurf / nsl
    chord, th = 0.07, 0.012
    dvec = (0.70710678, -0.70710678)
    nvec = (0.70710678, 0.70710678)
    cross = []
    for (su, sv) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        cross.append((dvec[0] * chord * 0.5 * su + nvec[0] * th * 0.5 * sv,
                      dvec[1] * chord * 0.5 * su + nvec[1] * th * 0.5 * sv))
    for i in range(nsl):
        off = (i - (nsl - 1) * 0.5) * pitch
        cz = zc + off * tz
        ms = place_on("slope_up", yc, cz, DOOR_SINK + DOOR_T * 0.5 + 0.03)
        local_prism_x(sbl, ms, cross, -ww * 0.5 - WELD * 2, ww * 0.5 + WELD * 2, GU)
    made.append(finish("MID_hatch_05", sbl, col, 0.0, True))
    # 门板刻线：30 mm 宽 / 15 mm 深 / 45° 侧棱（沿 Y 两条 + 沿折线两条）
    yc = 0.5 * (HATCH_T[0] + HATCH_T[1])
    half = (HATCH_T[1] - HATCH_T[0]) * 0.5 - LIP_W
    z0 = HATCH_Z[0] + LIP_W
    z1 = HATCH_Z[1] - LIP_W
    for (facet, zc) in (("face", z0), ("slope_up", z1)):
        g = groove_prism(col, facet, yc, zc, half)
        cut(door, g)
    for yy in (HATCH_T[0] + LIP_W, HATCH_T[1] - LIP_W):
        for (facet, za, zb) in (("face", z0, ZS), ("slope_up", ZS, z1)):
            g = groove_prism(col, facet, yy, 0.5 * (za + zb), abs(zb - za) * 0.5)
            cut(door, g)
    clip_to_silhouette(door)
    add_bevel(door, BT["tiny"])
    made.append(door)
    made.append(glass)
    # 窗框：明确凸起（贴门板法向，6 mm 高，自带倒角）
    sb = SB()
    for (facet, zc, hy, hu) in (("slope_up", WIN_Z[0], 0.5 * (WIN_Y[1] - WIN_Y[0]) + EDGE_T, EDGE_T),
                                ("slope_up", WIN_Z[1], 0.5 * (WIN_Y[1] - WIN_Y[0]) + EDGE_T, EDGE_T)):
        m = place_on(facet, 0.5 * (WIN_Y[0] + WIN_Y[1]), zc, DOOR_SINK)
        lbox(sb, -hy, hy, -hu, hu, 0.0, EDGE_T, GU, m)
    for yy in (WIN_Y[0] - EDGE_T * 0.5, WIN_Y[1] + EDGE_T * 0.5):
        m = place_on("slope_up", yy, 0.5 * (WIN_Z[0] + WIN_Z[1]), DOOR_SINK)
        lbox(sb, -EDGE_T, EDGE_T, -(0.5 * (WIN_Z[1] - WIN_Z[0]) + EDGE_T), 0.5 * (WIN_Z[1] - WIN_Z[0]) + EDGE_T,
             0.0, EDGE_T, GU, m)
    # 铰链：两个圆柱轴套，明确凸起在门板左侧
    hy0 = HATCH_T[0] + LIP_W * 2.0
    for zz in (HATCH_Z[0] + (HATCH_Z[1] - HATCH_Z[0]) * 0.25, HATCH_Z[0] + (HATCH_Z[1] - HATCH_Z[0]) * 0.55):
        facet = "face" if zz < ZS else "slope_up"
        m = place_on(facet, hy0, zz, DOOR_SINK)
        cyl_hw(sb, m, MOUNT_BORE, EDGE_T * 1.5, 0.0, EDGE_T * 1.6, GU)
    hw = finish("MID_hatch_03", sb, col, 0.0, True)
    add_bevel(hw, BT["tiny"])
    made.append(hw)
    return made


def cyl_hw(sb, m4, r, h, n0, n1, mat):
    "局部坐标下沿 X（=+Y world）的短圆柱"
    seg = 14
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append(m4 @ Vector((-h, r * math.cos(a), n0 + r * math.sin(a))))
        B.append(m4 @ Vector((h, r * math.cos(a), n0 + r * math.sin(a))))
    sb.face([tuple(p) for p in A][::-1], mat)
    sb.face([tuple(p) for p in B], mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(tuple(A[k]), tuple(A[k2]), tuple(B[k2]), tuple(B[k]), mat)


def groove_prism(col, facet, yc, zc, half_span):
    "刻线挖刀：局部梯形截面（表面 ±w/2，深 d 处 ±(w/2-d)）沿面内切向拉伸"
    w = SD["groove_w"]; d = SD["groove_d"]
    hu = w * 0.5
    hb = w * 0.5 - d
    e = WELD
    m = place_on(facet, yc, zc, 0.0)
    quad = [(-hu, -e), (hu, -e), (hb, d), (-hb, d)]
    A = [m @ Vector((u, -half_span, v)) for (u, v) in quad]
    B = [m @ Vector((u, half_span, v)) for (u, v) in quad]
    sb = SB()
    sb.face([tuple(p) for p in A][::-1], OR)
    sb.face([tuple(p) for p in B], OR)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(tuple(A[i]), tuple(A[j]), tuple(B[j]), tuple(B[i]), OR)
    return finish("CUT_groove", sb, col, 0.0, True)


# ============================================================ 端框 / 内衬 / 骨架
def build_ends(col):
    made = []
    for nm, y0 in (("MID_endframe_front_01", Y_FRONT + WELD),
                   ("MID_endframe_rear_01", Y_REAR - SHELL_T - WELD)):
        ring = (SEC.offset(SHELL_T + LINER_T + WELD) +
                SEC.offset(SHELL_T + LINER_T + WELD + LIP_W)[::-1])
        ob = extrude(nm, col, ring, y0, y0 + SHELL_T, OR)
        clip_to_silhouette(ob)
        made.append(ob)
    return made


def build_liner(col):
    band = SEC.offset(SHELL_T) + SEC.offset(SHELL_T + LINER_T)[::-1]
    ob = extrude("MID_liner_01", col, band, Y_FRONT + SHELL_T, Y_REAR - SHELL_T, GU)
    clip_to_silhouette(ob)
    return ob


def build_ribs(col):
    sb = SB()
    band = (SEC.offset(SHELL_T + LINER_T + WELD) +
            SEC.offset(SHELL_T + LINER_T + WELD + RIB_W)[::-1])
    for y in RIBS:
        prism_y(sb, band, y - RIB_T3 * 0.5, y + RIB_T3 * 0.5, GU)
    # 上 / 下斜面纵梁：方管，坐肋，通长
    for facet in ("slope_up", "slope_lo"):
        x, z, nx, nz = SEC.at(facet, 0.5, SHELL_T + LINER_T)
        tx, tz = -nz, nx
        pts = []
        for (su, sn) in ((-STR_T * 0.5, 0.0), (STR_T * 0.5, 0.0),
                         (STR_T * 0.5, -STR_T), (-STR_T * 0.5, -STR_T)):
            pts.append((x + tx * su + nx * sn, z + tz * su + nz * sn))
        prism_y(sb, pts, Y_HEAD1, ENDF_FRONT, GU)
    # 竖撑：舱口内侧方管，每肋一站
    bx = XO - spec.front_frac(M["strut_x_px"]) * D
    zt = spec.front_z(M["strut_y_px"][0]); zb = spec.front_z(M["strut_y_px"][1])
    for y in RIBS:
        box(sb, bx - STRUT_T, bx, y - STRUT_T * 0.5, y + STRUT_T * 0.5, zb, zt, GU)
    # 三角撑：舱底到 slope_lo 内面
    for y in RIBS:
        a = SEC.at("slope_lo", 0.5, SHELL_T + LINER_T)
        prism_y(sb, [(bx, zb), (bx + GUS_L, zb), (bx + GUS_L, zb - GUS_D)],
                y - GUS_T * 0.5, y + GUS_T * 0.5, GU)
    # 贴内衬的分段加强筋（只落在肋与肋之间，不与肋重叠）
    stf = SEC.band("face", ZBAND + SM, ZSTRIPE - SM,
                   SHELL_T + LINER_T + WELD, SHELL_T + LINER_T + WELD + STIFF_D)
    for k in range(len(RIBS) - 1):
        ya = RIBS[k] + RIB_T3
        yb = RIBS[k + 1] - RIB_T3
        n = max(1, int((yb - ya) / (RIB_T * 0.5)))
        seg = (yb - ya - (n - 1) * RIB_T3) / n
        for i in range(n):
            y0 = ya + i * (seg + RIB_T3)
            prism_y(sb, stf, y0, y0 + seg, GU)
    # 唇口护条：lip_lo 端头方钢，全长
    xr, zr, nrx, nrz = SEC.at("lip_lo", 0.85, SHELL_T + LIP_RAIL * 0.5)
    hh = LIP_RAIL * 0.5
    box(sb, xr - hh, xr + hh, Y_FRONT, ENDF_FRONT, zr - hh, zr + hh, GU)
    ob = finish("MID_frame_int_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    return ob


def build_bay(col):
    "设备舱：bay_px 多边形 × extrude；舱口内侧面开两块检修格（下沉）+ 两格之间 4 道横百叶"
    px = M["bay_px"]
    poly = [(XO - spec.front_frac(a[0]) * D, spec.front_z(a[1])) for a in px]
    sb = SB()
    prism_y(sb, poly, Y_HEAD1, Y_REAR - SHELL_T, GU)
    ob = finish("MID_bay_01", sb, col, 0.0, True)
    xw = XO - spec.front_frac(992.0) * D
    zc1 = sorted((spec.front_z(551.0), spec.front_z(566.0)))
    zc2 = sorted((spec.front_z(587.0), spec.front_z(604.0)))
    ybs = 0.5 * (Y_HEAD1 + Y_REAR - SHELL_T)
    half_y = (Y_REAR - SHELL_T - Y_HEAD1) * 0.5 - LIP_W
    plates = SB()
    for (za, zb_) in (zc1, zc2):
        hz = (zb_ - za) * 0.5
        m = place_at_x(xw, ybs, 0.5 * (za + zb_))
        cutc = SB()
        lbox(cutc, -half_y, half_y, -hz, hz, -WELD, CELL_SINK, OR, m)
        cut(ob, finish("CUT_cell", cutc, col, 0.0, True))
        lbox(plates, -half_y + WELD, half_y - WELD, -hz + WELD, hz - WELD,
             CELL_SINK - WELD, CELL_SINK, BK, m)
        lbox(plates, -half_y * 0.35, -half_y * 0.1, -hz * 0.25, hz * 0.25,
             CELL_SINK, CELL_SINK + CELL_WALL, LG, m)
        lbox(plates, half_y * 0.45, half_y * 0.8, -hz * 0.12, hz * 0.12,
             CELL_SINK, CELL_SINK + CELL_WALL, LG, m)
    z0b, z1b = zc2[1], zc1[0]
    for k in range(4):
        zz = z0b + (z1b - z0b) * (k + 0.5) / 4.0
        m = place_at_x(xw, ybs, zz)
        lbox(plates, -half_y, half_y, -EDGE_T, EDGE_T, 0.0, BLADE_W, GU, m)
    ob2 = finish("MID_bay_02", plates, col, 0.0, True)
    clip_to_silhouette(ob)
    clip_to_silhouette(ob2)
    return [ob, ob2]


def build_mounts(col):
    sb = SB()
    cx = XO - spec.front_frac(M["mount_px"][0]) * D
    cz = spec.front_z(0.5 * (M["mount_px"][1] + M["mount_px"][3]))
    for y in MOUNTS:
        cyl_y(sb, cx, cz, y - MOUNT_L * 0.5, y + MOUNT_L * 0.5, MOUNT_R, 24, GU)
        cyl_y(sb, cx, cz, y - MOUNT_L * 0.5 - RIB_T3, y - MOUNT_L * 0.5, MOUNT_R * 1.15, 24, GU)
        cyl_y(sb, cx, cz, y + MOUNT_L * 0.5, y + MOUNT_L * 0.5 + RIB_T3, MOUNT_R * 1.15, 24, GU)
    ob = finish("MID_mount_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    return ob
def prism_x(sb, pts_yz, x0, x1, mat):
    A = [(x0, y, z) for y, z in pts_yz]
    B = [(x1, y, z) for y, z in pts_yz]
    sb.tri_cap(A, mat, "yz")
    sb.tri_cap(B, mat, "yz")
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def hex_head(sb, m4, af, rise, mat):
    r = af * 0.5 / math.cos(math.radians(30.0))
    A = []; B = []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        A.append(m4 @ Vector((r * math.cos(a), r * math.sin(a), 0.0)))
        B.append(m4 @ Vector((r * math.cos(a), r * math.sin(a), rise)))
    sb.face([tuple(p) for p in A][::-1], mat)
    sb.face([tuple(p) for p in B], mat)
    for k in range(6):
        j = (k + 1) % 6
        sb.quad(tuple(A[k]), tuple(A[j]), tuple(B[j]), tuple(B[k]), mat)


def ring_plate(sb, m4, r0, r1, n0, n1, mat, seg=20):
    "局部坐标下的圆环板（锁点座）"
    loops = []
    for (r, n) in ((r0, n0), (r1, n0), (r1, n1), (r0, n1)):
        loops.append([m4 @ Vector((r * math.cos(2 * math.pi * k / seg),
                                   r * math.sin(2 * math.pi * k / seg), n)) for k in range(seg)])
    m = len(loops)
    for k in range(m):
        a = loops[k]; b = loops[(k + 1) % m]
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(tuple(a[i]), tuple(a[j]), tuple(b[j]), tuple(b[i]), mat)


# ============================================================ 局部坐标通用件
def revolve_z(sb, m4, prof, seg, mat):
    "把闭合 (r,z) 轮廓绕局部 Z 轴转一圈（r>0）"
    loops = []
    for r, z in prof:
        loops.append([m4 @ Vector((r * math.cos(2 * math.pi * k / seg),
                                   r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    n = len(loops)
    for i in range(n):
        a = loops[i]; b = loops[(i + 1) % n]
        for k in range(seg):
            k2 = (k + 1) % seg
            sb.quad(tuple(a[k]), tuple(a[k2]), tuple(b[k2]), tuple(b[k]), mat)


def local_plate(sb, m4, quads, loops, t0, t1, mat):
    "局部 XY 平面上的面片集合 + 边界环，挤出 t0..t1 成封闭实体"
    for q in quads:
        A = [tuple(m4 @ Vector((p[0], p[1], t0))) for p in q]
        B = [tuple(m4 @ Vector((p[0], p[1], t1))) for p in q]
        sb.face(A[::-1], mat)
        sb.face(B, mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a = lp[i]; b = lp[(i + 1) % n]
            sb.quad(tuple(m4 @ Vector((a[0], a[1], t0))), tuple(m4 @ Vector((b[0], b[1], t0))),
                    tuple(m4 @ Vector((b[0], b[1], t1))), tuple(m4 @ Vector((a[0], a[1], t1))), mat)


def local_plate_z(sb, m4, pts_xy, z0, z1, mat):
    "局部 XY 多边形沿局部 Z 挤出的封闭棱柱"
    A = [tuple(m4 @ Vector((x, y, z0))) for x, y in pts_xy]
    B = [tuple(m4 @ Vector((x, y, z1))) for x, y in pts_xy]
    sb.face(A, mat)
    sb.face(B[::-1], mat)
    n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def lbox2(sb, m4, x0, x1, y0, y1, z0, z1, mat):
    lbox(sb, x0, x1, y0, y1, z0, z1, mat, m4)


# ============================================================ 标识与紧固件
def stripe_pieces():
    pieces = []
    q = STRIPE_A * 0.5 * math.sqrt(2.0)
    st0 = spec.y_of(M["stripe_t"][0])
    st1 = spec.y_of(M["stripe_t"][1])
    pitch = (st1 - st0) / 12.0
    clear = SM * 0.5 + BT["small"] + WELD
    for i in range(12):
        if i == 0:
            continue
        yv = st0 + (i + 0.5) * pitch
        poly = [(yv - STRIPE_HB + q, ZSTRIPE + STRIPE_HB + q),
                (yv + q, ZSTRIPE),
                (yv - STRIPE_HB + q, ZSTRIPE - STRIPE_HB - q),
                (yv - STRIPE_HB - q, ZSTRIPE - STRIPE_HB + q),
                (yv - q, ZSTRIPE),
                (yv - STRIPE_HB - q, ZSTRIPE + STRIPE_HB - q)]
        for pts in (clip_z(poly, ZSTRIPE + clear, ZSTRIPE + STRIPE_HB),
                    clip_z(poly, ZSTRIPE - STRIPE_HB, ZSTRIPE - clear)):
            if len(pts) >= 3:
                pieces.append(pts)
    return pieces


def _area2(lp):
    return sum(lp[i][0] * lp[(i + 1) % len(lp)][1] - lp[(i + 1) % len(lp)][0] * lp[i][1]
               for i in range(len(lp)))


def _chamf_rect(x0, x1, z0, z1, c):
    return [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1),
            (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]


def _clip_half(poly, a, b, keep_pos):
    nx = -(b[1] - a[1])
    nz = (b[0] - a[0])
    out = []
    n = len(poly)
    for i in range(n):
        p = poly[i]
        q = poly[(i + 1) % n]
        dp = (p[0] - a[0]) * nx + (p[1] - a[1]) * nz
        dq = (q[0] - a[0]) * nx + (q[1] - a[1]) * nz
        sp = dp >= 0
        sq = dq >= 0
        if sp == keep_pos:
            out.append(p)
        if sp != sq:
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def plate_holes(sb, outer, holes, x0, x1, mat):
    "带孔多边形沿 X 挤出的闭合板（tessellate_polygon + 侧壁）"
    hs = [h[::-1] if _area2(h) * _area2(outer) > 0 else list(h) for h in holes]
    loops = [list(outer)] + hs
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


def build_marks(col):
    xf = SEC.face_x()
    sb_st = SB()
    for pts in stripe_pieces():
        if min(p[0] for p in pts) < Y_FRONT + BOLT_IN:
            continue
        prism_x(sb_st, pts, xf + WELD, xf + WELD + DECAL_T, WH)
    ob_s = finish("MID_stripe_01", sb_st, col, 0.0, True)
    z0, z1 = M["num_z"]
    h = z1 - z0
    w = NUM_W_K * h
    t = NUM_T_K * h
    gap = NUM_GAP_K * h
    total = 2.0 * w + gap
    nu0 = spec.y_of(M["num_t"][0])
    nu1 = spec.y_of(M["num_t"][1])
    g0 = nu0 + (nu1 - nu0 - total) * 0.5
    g8 = g0 + w + gap
    zm = 0.5 * (z0 + z1)
    x0 = xf + WELD
    x1 = xf + WELD + DECAL_T
    sb = SB()
    # 0：外框切 0.18，孔切 0.08，孔被斜杠分成两块
    outer0 = _chamf_rect(g0, g0 + w, z0, z1, 0.18)
    hole0 = _chamf_rect(g0 + t, g0 + w - t, z0 + t, z1 - t, 0.08)
    pa = (g0 + t, z0 + t)
    pb = (g0 + w - t, z1 - t)
    dx = pb[0] - pa[0]
    dz = pb[1] - pa[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L, dx / L
    hp = 0.09
    la = (pa[0] + nx * hp, pa[1] + nz * hp)
    lb = (pb[0] + nx * hp, pb[1] + nz * hp)
    ma = (pa[0] - nx * hp, pa[1] - nz * hp)
    mb = (pb[0] - nx * hp, pb[1] - nz * hp)
    up = _clip_half(hole0, la, lb, True)
    lo = _clip_half(hole0, ma, mb, False)
    holes0 = [h for h in (up, lo) if len(h) >= 3]
    plate_holes(sb, outer0, holes0, x0, x1, WH)
    # 8：外框切 0.18，上下两孔各切 0.08
    outer8 = _chamf_rect(g8, g8 + w, z0, z1, 0.18)
    hu = _chamf_rect(g8 + t, g8 + w - t, zm + t * 0.5, z1 - t, 0.08)
    hl = _chamf_rect(g8 + t, g8 + w - t, z0 + t, zm - t * 0.5, 0.08)
    plate_holes(sb, outer8, [hu, hl], x0, x1, WH)
    ob_n = finish("MID_number_01", sb, col, 0.0, True)
    return [ob_s, ob_n]


LABEL_PTS = [(430, 597), (460, 585), (430, 623), (653, 607)]


def facet_of(z):
    return "face" if ZBAND <= z <= ZS else ("slope_lo" if z < ZBAND else "slope_up")


def build_labels(col):
    sb = SB()
    for (px, py) in LABEL_PTS:
        y = spec.y_of(spec.t_of_px(px))
        z = spec.z_of_px(py)
        facet = facet_of(z)
        if facet == "face" and spec.t_of_px(px) > spec.t_of_px(637.0):
            continue
        m = place_on(facet, y, z, WELD)
        lbox(sb, -LAB_W * 0.5, LAB_W * 0.5, -LAB_H * 0.5, LAB_H * 0.5, 0.0, EDGE_T * 0.5, GU, m)
        lbox(sb, -LAB_W * 0.5 + EDGE_T, LAB_W * 0.5 - EDGE_T, -LAB_H * 0.5 + EDGE_T,
             LAB_H * 0.5 - EDGE_T, EDGE_T * 0.5, EDGE_T, LG, m)
        lbox(sb, -LAB_W * 0.4, LAB_W * 0.4, -LAB_H * 0.3, LAB_H * 0.3, EDGE_T, EDGE_T * 1.4, LG, m)
    ob = finish("MID_label_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    return ob


def build_fasteners(col, fps):
    "螺栓：先按 keepout 剔除，再对最终外表面并集射线落地；返回 (对象, 删除清单)"
    RAISE_POLY[:] = [[(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["raise_px"]]]
    names = ["MID_armor_up_01", "MID_armor_mid_01", "MID_armor_shoulder_01",
             "MID_armor_band_01", "MID_armor_band_02", "MID_raise_01", "MID_hatch_01", "MID_cap_01"]
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    trees = []
    for nm in names:
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            trees.append((nm, BVHTree.FromObject(ob, deps)))
    head = SD["bolt_M16_head"]
    pitch = SD["bolt_pitch"]
    sb = SB()
    BOLT_PTS[:] = []
    removed = []
    counts = {}
    rows = []
    for dz in (BOLT_IN, -BOLT_IN):
        for zc in (ZSTRIPE + dz, ZS - dz, ZBAND + dz):
            rows.append(zc)
    for z in rows:
        facet = facet_of(z)
        n = int((Y_REAR - Y_FRONT - 2 * BOLT_IN) / pitch)
        for k in range(n + 1):
            y = Y_FRONT + BOLT_IN + k * pitch
            if y > Y_REAR - BOLT_IN:
                break
            reason = _keepout(y, z, fps)
            if reason is not None:
                removed.append({"why": reason, "z": round(z, 3), "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
                counts[reason] = counts.get(reason, 0) + 1
                continue
            parent = parent_of(y, z)
            m = place_on(facet, y, z, WELD)
            o = Vector((m.translation.x, m.translation.y, m.translation.z))
            nv = Vector((m.col[2][0], m.col[2][1], m.col[2][2]))
            start = o + nv * 0.30
            best = None
            for (nm, tree) in trees:
                hit, nor, idx, dist = tree.ray_cast(start, -nv, 1.0)
                if hit is not None and (best is None or dist < best[0]):
                    best = (dist, nm, hit)
            bad = None
            if best is None:
                bad = "no_hit"
            elif best[1] != parent:
                bad = "hit:" + best[1]
            elif (best[2] - o).length > 0.003:
                bad = "gap"
            if bad is not None:
                removed.append({"why": bad, "z": round(z, 3), "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
                counts[bad if bad.startswith("hit") is False else "hit_other_panel"] = counts.get(bad, 0) + 1
                continue
            BOLT_PTS.append({"y": round(y, 4), "z": round(z, 4), "panel": parent,
                             "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
            hex_head(sb, m, head, BOLT_RISE, LG)
    ob = finish("MID_fastener_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    kept = sum(1 for _ in ())
    return ob, removed, counts


# ============================================================ 连接颈 / 端盖 / 红灯
ENDF_Y0 = 7.3521
ENDF_FRONT = ENDF_Y0 - WELD
NECK_P4 = None


def _tri_margin(p, tri, m):
    "点在三角形内或距边 <= m"
    cy = sum(q[0] for q in tri) / 3.0
    cz = sum(q[1] for q in tri) / 3.0
    for i in range(3):
        a = tri[i]
        b = tri[(i + 1) % 3]
        ex, ez = b[0] - a[0], b[1] - a[1]
        nx, nz = -ez, ex
        # 朝质心一侧
        if nx * (cy - a[0]) + nz * (cz - a[1]) < 0:
            nx, nz = -nx, -nz
        L = math.hypot(nx, nz) or 1.0
        if (nx * (p[0] - a[0]) + nz * (p[1] - a[1])) / L < -m:
            return False
    return True


def _poly_margin(p, poly, m):
    "点在多边形内，或到边界 <= m"
    n = len(poly)
    inside = False
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            xx = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / ((b[1] - a[1]) or 1e-9)
            if p[0] < xx:
                inside = not inside
    if inside:
        return True
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ex, ez = b[0] - a[0], b[1] - a[1]
        L2 = ex * ex + ez * ez
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / L2))
        if math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ez * t)) <= m:
            return True
    return False


RAISE_POLY = []
LINK_T = 0.08


def _keepout(y, z, fps):
    m = 0.03
    for (did, kind, fy, fz, fw, fh) in fps:
        if kind in ("round_cap", "ring_decal"):
            if math.hypot(y - fy, z - fz) <= fw * 0.5 + m:
                return "detail:" + did
        elif abs(y - fy) <= fw * 0.5 + m and abs(z - fz) <= fh * 0.5 + m:
            return "detail:" + did
    if BAND_TRI and _tri_margin((y, z), BAND_TRI[0], m):
        return "band_chamfer"
    if (HATCH_T[0] - (DOOR_GAP + m) <= y <= HATCH_T[1] + (DOOR_GAP + m)
            and HATCH_Z[0] - (DOOR_GAP + m) <= z <= HATCH_Z[1] + (DOOR_GAP + m)):
        return "hatch"
    if RAISE_POLY and _poly_margin((y, z), RAISE_POLY[0], m):
        return "raise"
    return None


def build_fasteners(col, fps):
    "螺栓：先按 keepout 剔除，再对最终外表面并集射线落地；返回 (对象, 删除清单)"
    RAISE_POLY[:] = [[(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["raise_px"]]]
    names = ["MID_armor_up_01", "MID_armor_mid_01", "MID_armor_shoulder_01",
             "MID_armor_band_01", "MID_armor_band_02", "MID_raise_01", "MID_hatch_01", "MID_cap_01"]
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    trees = []
    for nm in names:
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            trees.append((nm, BVHTree.FromObject(ob, deps)))
    head = SD["bolt_M16_head"]
    pitch = SD["bolt_pitch"]
    sb = SB()
    BOLT_PTS[:] = []
    removed = []
    counts = {}
    rows = []
    for dz in (BOLT_IN, -BOLT_IN):
        for zc in (ZSTRIPE + dz, ZS - dz, ZBAND + dz):
            rows.append(zc)
    for z in rows:
        facet = facet_of(z)
        n = int((Y_REAR - Y_FRONT - 2 * BOLT_IN) / pitch)
        for k in range(n + 1):
            y = Y_FRONT + BOLT_IN + k * pitch
            if y > Y_REAR - BOLT_IN:
                break
            reason = _keepout(y, z, fps)
            if reason is not None:
                removed.append({"why": reason, "z": round(z, 3), "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
                counts[reason] = counts.get(reason, 0) + 1
                continue
            parent = parent_of(y, z)
            m = place_on(facet, y, z, WELD)
            o = Vector((m.translation.x, m.translation.y, m.translation.z))
            nv = Vector((m.col[2][0], m.col[2][1], m.col[2][2]))
            start = o + nv * 0.30
            best = None
            for (nm, tree) in trees:
                hit, nor, idx, dist = tree.ray_cast(start, -nv, 1.0)
                if hit is not None and (best is None or dist < best[0]):
                    best = (dist, nm, hit)
            bad = None
            if best is None:
                bad = "no_hit"
            elif best[1] != parent:
                bad = "hit:" + best[1]
            elif (best[2] - o).length > 0.003:
                bad = "gap"
            if bad is not None:
                removed.append({"why": bad, "z": round(z, 3), "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
                counts[bad if bad.startswith("hit") is False else "hit_other_panel"] = counts.get(bad, 0) + 1
                continue
            BOLT_PTS.append({"y": round(y, 4), "z": round(z, 4), "panel": parent,
                             "px": int(round(spec.t_of_px(y) * 834.0 + 64.0))})
            hex_head(sb, m, head, BOLT_RISE, LG)
    ob = finish("MID_fastener_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    kept = sum(1 for _ in ())
    return ob, removed, counts


# ============================================================ 连接颈 / 端盖 / 红灯
ENDF_Y0 = 7.3521
ENDF_FRONT = ENDF_Y0 - WELD
NECK_P4 = None


def _tang(a, b):
    dx = b[0] - a[0]
    dz = b[1] - a[1]
    L = math.hypot(dx, dz) or 1e-9
    return dx / L, dz / L


def neck_subdiv():
    "P = 上斜面 / 立面 / 下斜面 4 点 -> 9 点（立面 4 份、两斜面各 2 份）"
    P = [SEC.outer[2], SEC.outer[3], SEC.outer[4], SEC.outer[5]]
    out = [P[0]]

    def ins(a, b, k):
        for i in range(1, k):
            t = i / float(k)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))

    ins(P[0], P[1], 2)
    out.append(P[1])
    ins(P[1], P[2], 4)
    out.append(P[2])
    ins(P[2], P[3], 2)
    out.append(P[3])
    return out


NECK_P = None


def neck_profile(d, dmax):
    "限长偏移（角点斜接，端点沿边法向；法向朝壳内）"
    global NECK_P
    if NECK_P is None:
        NECK_P = neck_subdiv()
    P = NECK_P
    n = len(P)
    joins = []
    for i in range(n):
        if i == 0 or i == n - 1:
            joins.append("end")
        else:
            t1 = _tang(P[i - 1], P[i])
            t2 = _tang(P[i], P[i + 1])
            n1 = (t1[1], -t1[0])
            n2 = (t2[1], -t2[0])
            c = n1[0] * n2[0] + n1[1] * n2[1]
            joins.append("bevel" if (abs(c) < 1.0 and 1.0 / math.sqrt(max(1e-9, (1 + c) * 0.5)) > 2.0) else "miter")
    out = []
    for i in range(n):
        p = P[i]
        if i == 0:
            t = _tang(P[0], P[1])
            nx, nz = t[1], -t[0]
            out.append((p[0] + nx * d, p[1] + nz * d))
        elif i == n - 1:
            t = _tang(P[-2], P[-1])
            nx, nz = t[1], -t[0]
            out.append((p[0] + nx * d, p[1] + nz * d))
        else:
            t1 = _tang(P[i - 1], P[i])
            t2 = _tang(P[i], P[i + 1])
            n1 = (t1[1], -t1[0])
            n2 = (t2[1], -t2[0])
            c = n1[0] * n2[0] + n1[1] * n2[1]
            if joins[i] == "bevel":
                out.append((p[0] + n1[0] * d, p[1] + n1[1] * d))
                out.append((p[0] + n2[0] * d, p[1] + n2[1] * d))
            else:
                mx = (n1[0] + n2[0]) / max(1e-9, (1.0 + c))
                mz = (n1[1] + n2[1]) / max(1e-9, (1.0 + c))
                out.append((p[0] + mx * d, p[1] + mz * d))
    return out


def neck_ring(d, t):
    a = neck_profile(d, NECK_D + 0.16)
    b = neck_profile(d + t, NECK_D + 0.16)
    return a + b[::-1]


def loft_tris(sb, polys, mat):
    loops = [[(x, y, z) for (x, z) in pts] for (y, pts) in polys]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        if len(a) != n or len(b) != n:
            raise RuntimeError("颈各站顶点数不等: %d vs %d" % (len(a), len(b)))
        for i in range(n):
            j = (i + 1) % n
            sb.face([a[i], a[j], b[j]], mat)
            sb.face([a[i], b[j], b[i]], mat)
    sb.tri_cap(loops[0], mat, "xz")
    sb.tri_cap(loops[-1], mat, "xz")


YE = 7.4721
GAP = Y_CAP0 - YE


def neck_blocks_poly(d0, d1, z0, z1):
    path = SEC.path_of(["slope_up", "face", "slope_lo"], z0, z1)
    a = offset_path(path, d0)
    b = offset_path(path, d1)
    return a + b[::-1]


def build_collar(col):
    "芯墙（平 C 带）+ 横块 + 竖柱 + 红灯/灯柱"
    made = []
    sb = SB()
    prism_y(sb, neck_ring(NECK_D, 0.03), YE + WELD, Y_CAP0 - WELD, BK)
    made.append(finish("MID_collar_01", sb, col, 0.0, True))
    # 横块（一个对象，多材质）
    for (bid, y0px, y1px, d0, mat, _note) in spec.MID08_NECK_BLOCKS:
        z0 = spec.z_of_px(y1px)
        z1 = spec.z_of_px(y0px)
        sbb = SB()
        prism_y(sbb, neck_blocks_poly(d0, NECK_D + WELD, z0, z1), YE + WELD, Y_CAP0 - WELD,
                MATS.index(mat))
        made.append(finish("MID_neck_blk_" + bid, sbb, col, 0.0, True))
    # 横块两端螺栓（N1 / N3 / N6，块高 >= 0.20）
    sb3 = SB()
    for (bid, y0px, y1px, d0, mat, _note) in spec.MID08_NECK_BLOCKS:
        if bid not in ("N1", "N3", "N6"):
            continue
        z0 = spec.z_of_px(y1px)
        z1 = spec.z_of_px(y0px)
        if z1 - z0 < 0.20:
            continue
        for yy in (YE + 0.08, Y_CAP0 - 0.08):
            for zz in (z0 + 0.06, z1 - 0.06):
                m = place_on(SEC.facet_at(zz), yy, zz, d0)
                hex_head(sb3, m, SD["bolt_M16_head"], BOLT_RISE, LG)
    made.append(finish("MID_neck_blk_02", sb3, col, 0.0, True))
    # 竖柱
    sb4 = SB()
    for (pid, f0, f1, y0px, y1px, d0) in spec.MID08_NECK_POSTS:
        z0 = spec.z_of_px(y1px)
        z1 = spec.z_of_px(y0px)
        prism_y(sb4, neck_blocks_poly(d0, NECK_D + WELD, z0, z1),
                YE + f0 * GAP + WELD, YE + f1 * GAP - WELD, GU)
    made.append(finish("MID_neck_post_01", sb4, col, 0.0, True))
    return made


def build_cap(col):
    made = []
    made += build_collar(col)
    # 端盖：等截面棱柱 + 两刀平面切角（后上 / 后下）
    base = SEC.outer + [SEC.outer[0]]
    YTL = spec.y_of(spec.t_of_px(666.0))
    sb2 = SB()
    prism_y(sb2, base, Y_CAP0, YTL, OR)
    cap_ob = finish("MID_cap_01", sb2, col, 0.0, True)
    zb2 = spec.z_of_px(620.0)
    for (P1, P2, corner) in (
            ((0.0, spec.y_of(spec.t_of_px(656.0)), ZT), (0.0, YTL, spec.z_of_px(524.0)),
             (0.0, YTL, ZT)),
            ((0.0, YTL, zb2), (0.0, spec.y_of(spec.t_of_px(653.0)), ZB), (0.0, YTL, ZB))):
        n = Vector((0.0, -(P2[2] - P1[2]), (P2[1] - P1[1])))
        n.normalize()
        if Vector((corner[0] - P1[0], corner[1] - P1[1], corner[2] - P1[2])).dot(n) < 0:
            n = -n
        chamfer_plane(cap_ob, P1, n)
    bm = bmesh.new()
    bm.from_mesh(cap_ob.data)
    nn = len([f for f in bm.faces if max((v.co - f.calc_center_median()).dot(f.normal) for v in f.verts) > 0.002])
    bm.free()
    if nn > 0:
        raise RuntimeError("端盖仍有非平面面 %d" % nn)
    bpy.context.view_layer.update()
    CAP_BVH[:] = [BVHTree.FromObject(cap_ob, bpy.context.evaluated_depsgraph_get())]
    made.append(cap_ob)
    # 端盖前缘竖向警示纹（薄板贴面 + 自带边缘）
    sb3 = SB()
    xf = SEC.face_x()
    yb0 = Y_CAP0 + spec.M_PER_PX
    yb1 = yb0 + spec.M_PER_PX * 4.0
    z0 = ZBAND + BOLT_IN; z1 = ZS - BOLT_IN
    seg = (z1 - z0) / 8.0
    for i in range(8):
        za = z0 + i * seg
        poly = [(yb0, za + WELD), (yb1, za - 0.22 + WELD),
                (yb1, za - 0.22 + seg - WELD), (yb0, za + seg - WELD)]
        poly = clip_z(poly, ZBAND + SM * 0.5 + 0.05, ZS - SM * 0.5 - 0.05)
        if len(poly) < 3:
            continue
        prism_x(sb3, poly, xf + WELD, xf + WELD + DECAL_T, WH if i % 2 == 0 else GU)
    made.append(finish("MID_cap_02", sb3, col, 0.0, True))
    # 顶部红灯 x2（端盖与主体之间的连接颈上）
    sb4 = SB()
    zneck = neck_profile(NECK_D, NECK_D + 0.16)[0][1]
    for k in range(2):
        yc = Y_NECK0 + (Y_CAP0 - Y_NECK0) * (k + 1) / 3.0
        x, z, nx, nz = SEC.at("lip_up", 0.5, 0.0)
        box(sb4, x - LAMP_R, x + LAMP_R, yc - LAMP_R * 0.5, yc + LAMP_R * 0.5, z, z + LAMP_H, RL)
        box(sb4, x - LAMP_R * 0.5, x + LAMP_R * 0.5, yc - LAMP_R * 0.5, yc + LAMP_R * 0.5,
            zneck, z, GU)
    made.append(finish("MID_lamp_01", sb4, col, 0.0, True))
    return made


def loft_y(sb, stations, mat):
    loops = [[(x, y, z) for x, z in pts] for y, pts in stations]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            sb.quad(a[i], a[j], b[j], b[i], mat)
    sb.tri_cap(loops[0], mat, "xz")
    sb.tri_cap(loops[-1], mat, "xz")



# ============================================================ D021 细节层（D1–D11）
def cap_zt_zb(y):
    "端盖在 y 处的上下边界（与 build_cap 同一套收分）"
    zt2 = spec.z_of_px(524.0)
    zb2 = spec.z_of_px(620.0)
    Yta = spec.y_of(spec.t_of_px(656.0))
    Ytl = spec.y_of(spec.t_of_px(666.0))
    Ybb = spec.y_of(spec.t_of_px(653.0))
    zt = ZT if y <= Yta else ZT + (y - Yta) / (Ytl - Yta) * (zt2 - ZT)
    zb = ZB if y <= Ybb else ZB + (y - Ybb) / (Ytl - Ybb) * (zb2 - ZB)
    return zt, zb


def cap_frame(y, z):
    "端盖上的件：从 (XO+1, y, z) 沿 -X 射线命中端盖表面，命中点/法向定坐标系"
    if not CAP_BVH:
        return place_on(SEC.facet_at(z), y, z, 0.0), SEC.facet_at(z)
    hit, nor, idx, dist = CAP_BVH[0].ray_cast(Vector((XO + 1.0, y, z)), Vector((-1.0, 0.0, 0.0)))
    if hit is None:
        return place_on(SEC.facet_at(z), y, z, 0.0), SEC.facet_at(z)
    Z = nor.normalized()
    if Z.x < 0:
        Z = -Z
    X = Vector((0.0, 1.0, 0.0))
    X = (X - Z * X.dot(Z)).normalized()
    Y = Z.cross(X)
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = hit
    return m, "cap"


def detail_frame(y, z):
    "像素换算点 -> 表面点上的局部坐标系（原点在表面，+Z 外法向，+X = 船 +Y）"
    if y > Y_CAP0:
        zt, zb = cap_zt_zb(y)
        k = (zt - zb) / (ZT - ZB)
        zs = ZB + (z - zb) / max(k, 1e-6)
        f = SEC.facet_at(zs)
        m = place_on(f, y, zs, 0.0)
        m.translation.z = z
        return m, f
    f = SEC.facet_at(z)
    return place_on(f, y, z, 0.0), f


def parent_of(y, z):
    if y > Y_CAP0:
        return "MID_cap_01"
    if z <= ZBAND:
        return "MID_armor_band_01" if y < YB else "MID_armor_band_02"
    if z >= ZS:
        return "MID_armor_shoulder_01"
    if z >= ZSTRIPE:
        return "MID_armor_up_01"
    return "MID_armor_mid_01"


def local_prism_x(sb, m4, pts_yz, x0, x1, mat):
    "局部 (y,z) 多边形沿局部 X 挤出"
    A = [tuple(m4 @ Vector((x0, q[0], q[1]))) for q in pts_yz]
    B = [tuple(m4 @ Vector((x1, q[0], q[1]))) for q in pts_yz]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def local_prism(sb, m4, pts_xz, y0, y1, mat):
    "局部 (x,z) 多边形沿局部 Y 拉伸"
    A = [tuple(m4 @ Vector((x, y0, z))) for x, z in pts_xz]
    B = [tuple(m4 @ Vector((x, y1, z))) for x, z in pts_xz]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def cyl_local_x(sb, m4, r, x0, x1, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append(tuple(m4 @ Vector((x0, r * math.cos(a), r * math.sin(a)))))
        B.append(tuple(m4 @ Vector((x1, r * math.cos(a), r * math.sin(a)))))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def cut_box(m4, w, h, depth, sb):
    lbox(sb, -w * 0.5, w * 0.5, -h * 0.5, h * 0.5, -depth, WELD, OR, m4)


def gen_round_cap(sb, m4, w, h, size, mat):
    d = size["d"]; hh = size["h"]
    b = min(EDGE_T * 0.4, hh * 0.3)
    hr = size.get("hole", 0.03)
    prof = [(d * 0.5, 0.0), (d * 0.5, hh - b), (d * 0.5 - b, hh), (hr, hh), (hr, 0.0)]
    revolve_z(sb, m4, prof, 24, mat)


def hex_frustum(sb, m4, af, z0, z1, c, mat):
    "六角柱 + 顶 45° 倒棱 c（封闭多面体）"
    R = af * 0.5 / math.cos(math.radians(30.0))
    loops = []
    for (r, z) in ((R, z0), (R, z1 - c), (R - c, z1)):
        loops.append([tuple(m4 @ Vector((r * math.cos(math.radians(60.0 * k)),
                                          r * math.sin(math.radians(60.0 * k)), z))) for k in range(6)])
    sb.face(loops[0][::-1], mat)
    sb.face(loops[-1], mat)
    for a, b in zip(loops, loops[1:]):
        for k in range(6):
            k2 = (k + 1) % 6
            sb.quad(a[k], a[k2], b[k2], b[k], mat)


def gen_ring_bolt(sb, m4s, size, mat):
    "环心螺栓：垫圈 Ø0.10 x 0.006 + 六角头（对边 af，高 0.035，顶 45° 倒棱 0.006），底面 z=-0.001"
    af = size.get("bolt", 0.08) * math.cos(math.radians(30.0))
    z0 = -0.001
    revolve_z(sb, m4s @ Matrix.Translation((0.0, 0.0, z0)),
              [(0.012, 0.0), (0.05, 0.0), (0.05, 0.006), (0.012, 0.006)], 24, mat)
    hex_frustum(sb, m4s @ Matrix.Translation((0.0, 0.0, z0 + 0.005)), af, 0.0, 0.035, 0.006, mat)


def gen_ring_decal(sb, m4, w, h, size, mat):
    d = size["d"]; bw = size["w"]
    r0, r1 = d * 0.5 - bw, d * 0.5
    revolve_z(sb, m4, [(r0, 0.0), (r1, 0.0), (r1, DECAL_T), (r0, DECAL_T)], 28, mat)
    gen_ring_bolt(sb, m4 @ Matrix.Translation((0.0, 0.0, DECAL_T + 0.001)), size, GU)


def gen_louver(sb, m4, w, h, size, mat):
    n = int(size.get("slats", 5))
    d = size.get("depth", 0.04)
    t = d * 0.28
    step = (h - t) / n
    for i in range(n):
        yc = -h * 0.5 + t * 0.5 + i * step
        local_prism(sb, m4, [(-w * 0.5 + t, 0.0), (w * 0.5 - t, 0.0),
                             (w * 0.5 - t, t * 1.6), (-w * 0.5 + t, t * 1.6)],
                    yc - t * 0.5, yc + t * 0.5, mat)


def gen_slot(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.4
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)


def gen_label(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.5
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.16, h * 0.16, t, t * 1.8, LG, m4)


def gen_label_framed(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.5
    fw = size.get("frame", 0.03)
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.18, h * 0.18, t, t * 1.8, WH, m4)
    e = WELD * 2.0
    ox0, ox1 = -w * 0.5, w * 0.5
    oy0, oy1 = -h * 0.5, h * 0.5
    for (x0, x1, y0, y1) in ((ox0, ox1, oy0, oy0 + fw), (ox0, ox1, oy1 - fw, oy1),
                             (ox0, ox0 + fw, oy0 + e, oy1 - e), (ox1 - fw, ox1, oy0 + e, oy1 - e)):
        lbox(sb, x0, x1, y0, y1, t, t + EDGE_T, mat, m4)


def gen_pocket(sb, m4, w, h, size, mat):
    "D9 机械凹槽内件：横管 + 法兰（底落槽底）+ 2 管卡 + U 形把手；局部 z 全在 [0, 0.145]"
    d = size.get("depth", 0.15)
    rc = 0.07
    r_tube, r_fl = 0.06, 0.075
    xa = -w * 0.5 + d * 0.3
    xb = w * 0.5 - d * 0.3
    m4a = m4 @ Matrix.Translation((0.0, 0.0, rc))
    cyl_local_x(sb, m4a, r_tube, xa, xb, 16, mat)
    for xs in (xa, xb - 0.04):
        cyl_local_x(sb, m4a, r_fl, xs, xs + 0.04, 20, mat)
    for xs in (xa + 0.25, xb - 0.25):
        lbox(sb, xs - 0.03, xs + 0.03, -0.09, 0.09, 0.0, 0.015 + WELD, mat, m4)
    hx0 = -w * 0.26
    hx1 = hx0 + d * 0.9
    th = 0.05
    ztop = 0.13
    u = [(hx0, 0.0), (hx0 + th, 0.0), (hx0 + th, ztop - th), (hx1 - th, ztop - th),
         (hx1 - th, 0.0), (hx1, 0.0), (hx1, ztop), (hx0, ztop)]
    local_prism(sb, m4, u, 0.12, 0.19, mat)
    # 区域：x 从 x(440) 到右壁内 0.03；v 全高内缩 0.03，挖掉 |v|<0.12 的管带
    xa2 = max(xa + 0.05, (spec.y_of(spec.t_of_px(440.0)) - spec.y_of(spec.t_of_px(442.0))))
    xb2 = xb - 0.03
    hv = h * 0.5 - 0.03
    vpipe = 0.0
    ph, ch, th2 = 0.08, 0.05, 0.008
    dv = (0.70710678, -0.70710678)
    nv = (0.70710678, 0.70710678)
    cross2 = []
    for (su, sv) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        cross2.append((dv[0] * ch * 0.5 * su + nv[0] * th2 * 0.5 * sv,
                       dv[1] * ch * 0.5 * su + nv[1] * th2 * 0.5 * sv))
    for sign in (1, -1):
        v0 = vpipe + sign * 0.12
        v1 = sign * hv
        lo2, hi2 = min(v0, v1), max(v0, v1)
        n2 = int((hi2 - lo2) / ph)
        for i in range(n2):
            vv = lo2 + (i + 0.5) * (hi2 - lo2) / n2
            ms = m4 @ Matrix.Translation((0.0, vv, 0.02))
            local_prism_x(sb, ms, cross2, xa2, xb2, mat)
    # 区域边框 0.03 宽 x 0.02 高
    for (u0, u1, v0, v1) in ((xa2 - 0.03, xb2 + 0.03, hv - 0.03, hv), (xa2 - 0.03, xb2 + 0.03, -hv, -hv + 0.03),
                             (xa2, xa2 + 0.03, -hv + 0.028, hv - 0.028),
                             (xb2 - 0.03, xb2, -hv + 0.028, hv - 0.028)):
        lbox(sb, u0, u1, v0, v1, 0.0, 0.02, mat, m4)


GEN = {"round_cap": gen_round_cap, "ring_decal": gen_ring_decal, "louver": gen_louver,
       "slot": gen_slot, "label": gen_label, "label_framed": gen_label_framed, "pocket": gen_pocket}


def resolve(px, size):
    out = []
    if isinstance(px, tuple):
        x0, y0, x1, y1 = px
        y = spec.y_of(spec.t_of_px(0.5 * (x0 + x1)))
        z = spec.z_of_px(0.5 * (y0 + y1))
        w = abs(spec.y_of(spec.t_of_px(x1)) - spec.y_of(spec.t_of_px(x0)))
        h = abs(spec.z_of_px(y0) - spec.z_of_px(y1))
        out.append((y, z, w, h))
    else:
        for (x, yy) in px:
            w = size.get("w", size.get("d", 0.2))
            h = size.get("h", size.get("d", 0.2))
            out.append((spec.y_of(spec.t_of_px(x)), spec.z_of_px(yy), w, h))
    return out


def cutter_for(mode, kind, m4, w, h, size, col):
    sb = SB()
    if kind == "round_cap":
        d = size["d"]
        revolve_z(sb, m4, [(0.002, -size.get("depth", 0.02)), (d * 0.5, -size.get("depth", 0.02)),
                           (d * 0.5, WELD), (0.002, WELD)], 24, OR)
    elif kind == "ring_decal":
        d = size["d"]; bw = size["w"]
        dep = DECAL_T + 0.001
        revolve_z(sb, m4, [(d * 0.5 - bw, -dep), (d * 0.5, -dep), (d * 0.5, WELD),
                           (d * 0.5 - bw, WELD)], 28, OR)
    else:
        cut_box(m4, w, h, size.get("depth", 0.02), sb)
    return finish("CUT_det", sb, col, 0.0, True)


def build_details(col):
    made = []
    skipped = []
    fps = []
    for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
        sb = SB()
        mi = MATS.index(mat) if isinstance(mat, str) else mat
        ok = True
        for (y, z, w, h) in resolve(px, size):
            if did == "D4":
                m4 = place_on("slope_up", y, z, -(SD["stack1_h"] + WELD))
                facet = "slope_up"
                parent = "MID_raise_01"
            elif did in ("D10", "D11"):
                m4, facet = cap_frame(y, z)
                parent = "MID_cap_01"
            else:
                m4, facet = detail_frame(y, z)
                parent = parent_of(y, z)
            fps.append((did, kind, y, z, w, h))
            par = bpy.data.objects.get(parent)
            if par is None:
                ok = False
                skipped.append((did, "父件不存在:" + parent))
                continue
            if mode in ("inset", "decal"):
                depth = size.get("depth", 0.02) if mode == "inset" else DECAL_T + 0.001
                cut(par, cutter_for(mode, kind, m4, w, h, size, col))
                if did == "D9":
                    for tgt in ("MID_liner_01", "MID_frame_int_01"):
                        ob_t = bpy.data.objects.get(tgt)
                        if ob_t is not None:
                            cut(ob_t, cutter_for(mode, kind, m4, w, h, size, col))
                mm = m4 @ Matrix.Translation((0.0, 0.0, -depth))
            else:
                mm = m4
            GEN[kind](sb, mm, w, h, size, mi)
        if not ok:
            continue
        ob = finish("MID_det_" + did, sb, col, 0.0, True)
        made.append(ob)
    return made, skipped, fps


def build_links(col):
    "舱顶/舱底横梁接到肋 + 铰座连接板到舱侧"
    sb = SB()
    bx_out = XO - spec.front_frac(968.0) * D
    xtop = XO - spec.front_frac(992.0) * D
    rib_in = XO - (SHELL_T + LINER_T + WELD + RIB_W)
    z_bay_top = spec.front_z(539.0)
    z_bay_bot = spec.front_z(614.0)
    yc = RIBS[len(RIBS) // 2]
    for zzz in (z_bay_top - LINK_T, z_bay_bot):
        box(sb, bx_out - LINK_T, rib_in + WELD, yc - LINK_T * 0.5, yc + LINK_T * 0.5,
            zzz, zzz + LINK_T, GU)
    for y in MOUNTS:
        box(sb, xtop + 0.14, xtop + 0.46, y - LINK_T * 0.5, y + LINK_T * 0.5,
            z_bay_top - WELD, z_bay_top + 0.22, GU)
    ob = finish("MID_link_01", sb, col, 0.0, True)
    clip_to_silhouette(ob)
    return ob


# ============================================================ 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made += build_shell(col)
    made.append(build_raise(col))
    made += build_hatch(col)
    made += build_ends(col)
    made.append(build_liner(col))
    made.append(build_ribs(col))
    made += build_bay(col)
    made.append(build_mounts(col))
    made += build_marks(col)
    made.append(build_labels(col))
    made += build_cap(col)
    det, skipped, fps = build_details(col)
    FPS[:] = fps
    made += det
    made.append(build_links(col))
    fast, removed, counts = build_fasteners(col, fps)
    made.append(fast)
    SKIPPED[:] = skipped
    BOLTS[:] = removed
    print("DSH_BOLTS " + json.dumps({"removed": len(removed), "counts": counts}, ensure_ascii=False))
    SKIPPED[:] = skipped
    for nm in list(BEVELS.keys()):
        ob2 = bpy.data.objects.get(nm)
        if ob2 is not None:
            add_bevel(ob2, BEVELS[nm])
    BEVELS.clear()
    print("DSH_DETAILS %d skipped %s" % (len(det), skipped))
    for pr in _CLIP:
        bpy.data.objects.remove(pr, do_unlink=True)
    _CLIP.clear()
    for ob in made:
        if ob is None:
            continue
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        for md in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
        ob.select_set(False)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.dissolve_degenerate(bm, dist=6e-4, edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    return [o.name for o in made if o is not None]
