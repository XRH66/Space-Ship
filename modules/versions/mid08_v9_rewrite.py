# -*- coding: utf-8 -*-
'''B0 08 侧模块 v9 —— 三视合一的「)」形薄壳装甲（D017）。

只提供 build(ctx)。坐标：船头 -Y，Z 上，只建 +X 侧。
z 来自侧视（z_of_px / front_z），壳深 X 来自俯视（mid08_depth），
截面形状来自正视（front_frac / shell_profile_px）。
'''
import bpy, bmesh, math, os, sys, json
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec

M = spec.MID08
SD = spec.STANDARD
C = spec.CORNER
XO = M['x_out']
T = SD['armor_t']
ZT = M['z_top']
ZB = M['z_bot']
MPX = spec.M_PER_PX

def ypx(px):
    return spec.y_of(spec.t_of_px(px))

Y0F = ypx(413.0)
Y0B = ypx(404.0)
Y1 = ypx(616.5)
YH0 = ypx(413.0)
YHR = ypx(503.0)
YJOG = ypx(525.0)
YC0 = ypx(637.0)
YC1 = ypx(666.0)
YSTR0 = ypx(417.0)
YSTR1 = ypx(537.0)

ZSH = spec.front_z(531.0)
ZKN = spec.front_z(614.0)
ZB5 = spec.front_z(646.0)
ZP6 = spec.front_z(640.0)
ZP7 = spec.front_z(636.0)
ZS = spec.z_of_px(573.0)
ZBAND = spec.z_of_px(618.0)
ZFRONT_TOP = spec.z_of_px(524.0)
ZREAR_TOP = spec.z_of_px(508.0)
ZBOT_SIDE = spec.z_of_px(641.0)
LIP = 0.209
K_Z = 0.744
K_L = 0.692
K_B = 0.974

MATS = ['M_Orange', 'M_Gunmetal', 'M_Black', 'M_White', 'M_LabelGrey', 'M_RedLamp']
OR, GU, BK, WH, LG, RL = 0, 1, 2, 3, 4, 5

def _srgb(r, g, b):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)

def _mats():
    out = []
    base = _srgb(184, 96, 54)
    for i, nm in enumerate(MATS):
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes.get('Principled BSDF')
        if b is None:
            b = nt.nodes.new('ShaderNodeBsdfPrincipled')
            o = nt.nodes.get('Material Output')
            if o is None:
                o = nt.nodes.new('ShaderNodeOutputMaterial')
            nt.links.new(b.outputs[0], o.inputs['Surface'])
        if i == 0:
            col, met, rgh = base, 0.15, 0.50
        elif i == 1:
            col, met, rgh = _srgb(52, 54, 58), 0.60, 0.42
        elif i == 2:
            col, met, rgh = _srgb(12, 12, 14), 0.30, 0.22
        elif i == 3:
            col, met, rgh = _srgb(215, 215, 210), 0.00, 0.55
        elif i == 4:
            col, met, rgh = _srgb(120, 122, 125), 0.35, 0.50
        else:
            col, met, rgh = (0.9, 0.01, 0.005, 1.0), 0.0, 0.4
        b.inputs['Base Color'].default_value = col
        b.inputs['Metallic'].default_value = met
        b.inputs['Roughness'].default_value = rgh
        if i == 5:
            if 'Emission Color' in b.inputs:
                b.inputs['Emission Color'].default_value = (1.0, 0.03, 0.01, 1.0)
            if 'Emission Strength' in b.inputs:
                b.inputs['Emission Strength'].default_value = 6.0
        m.diffuse_color = col
        out.append(m)
    return out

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
        return ((P[a][0] - P[o][0]) * (P[b][1] - P[o][1]) - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0]))
    def inside(p, a, b, c):
        return cross(p, a, b) > 1e-12 and cross(p, b, c) > 1e-12 and cross(p, c, a) > 1e-12
    out = []
    guard = 0
    while len(idx) > 3 and guard < 5000:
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
    def __init__(self):
        self.v = []; self.key = {}; self.f = []; self.fm = []
    def vid(self, p):
        k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        i = self.key.get(k)
        if i is None:
            i = len(self.v); self.key[k] = i; self.v.append(k)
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
            self.f.append(ids); self.fm.append(mat)
    def tri_cap(self, pts, mat, plane):
        if plane == 'xz':
            P = [(p[0], p[2]) for p in pts]
        elif plane == 'yz':
            P = [(p[1], p[2]) for p in pts]
        else:
            P = [(p[0], p[1]) for p in pts]
        for a, b, c in ear_clip(P):
            self.face([pts[a], pts[b], pts[c]], mat)

def box(sb, x0, x1, y0, y1, z0, z1, mat):
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    sb.face(a[::-1], mat); sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.face([a[i], a[j], b[j], b[i]], mat)

def prism_y(sb, pts_xz, y0, y1, mat):
    A = [(x, y0, z) for x, z in pts_xz]
    B = [(x, y1, z) for x, z in pts_xz]
    sb.tri_cap(A, mat, 'xz'); sb.tri_cap(B, mat, 'xz')
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.face([A[i], A[j], B[j], B[i]], mat)

def prism_x(sb, pts_yz, x0, x1, mat, cap=True):
    dd = []
    for q in pts_yz:
        if not dd or abs(q[0] - dd[-1][0]) > 1e-7 or abs(q[1] - dd[-1][1]) > 1e-7:
            dd.append(q)
    if len(dd) > 2 and abs(dd[0][0] - dd[-1][0]) < 1e-7 and abs(dd[0][1] - dd[-1][1]) < 1e-7:
        dd.pop()
    pts_yz = dd
    A = [(x0, y, z) for y, z in pts_yz]
    B = [(x1, y, z) for y, z in pts_yz]
    n = len(pts_yz)
    if cap and n >= 3:
        ca = (sum(p[0] for p in A) / n, sum(p[1] for p in A) / n, sum(p[2] for p in A) / n)
        cb = (sum(p[0] for p in B) / n, sum(p[1] for p in B) / n, sum(p[2] for p in B) / n)
        for i in range(n):
            j = (i + 1) % n
            sb.face([ca, A[i], A[j]], mat)
            sb.face([cb, B[j], B[i]], mat)
    for i in range(n):
        j = (i + 1) % n
        sb.face([A[i], A[j], B[j], B[i]], mat)

def loft(sb, stations, mat, cap0=True, cap1=True):
    loops = [[(x, y, z) for x, z in pts] for y, pts in stations]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            sb.face([a[i], a[j], b[j], b[i]], mat)
    if cap0:
        sb.tri_cap(loops[0], mat, 'xz')
    if cap1:
        sb.tri_cap(loops[-1], mat, 'xz')

def _bisect(ob, planes):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               dist=1e-6, plane_co=co, plane_no=no, clear_outer=True)
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    if bnd:
        bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()

def _seal(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    be = [e for e in bm.edges if len(e.link_faces) == 1]
    if be:
        bmesh.ops.holes_fill(bm, edges=be, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

def _finish(name, sb, col, bevel=0.0, cut=None, seg=2, smooth=False):
    mats = _mats()
    me = bpy.data.meshes.new(name)
    me.from_pydata(sb.v, [], sb.f)
    if len(me.polygons) != len(sb.f):
        raise RuntimeError('%s: faces %d/%d' % (name, len(me.polygons), len(sb.f)))
    used = sorted(set(sb.fm))
    for g in used:
        me.materials.append(mats[g])
    loc = {g: i for i, g in enumerate(used)}
    for k, p in enumerate(me.polygons):
        p.material_index = loc[sb.fm[k]]
        p.use_smooth = bool(smooth)
    me.validate(verbose=False); me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if cut:
        _bisect(ob, cut)
    if bevel > 0:
        b = ob.modifiers.new('BEVEL', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(40.0)
        b.use_clamp_overlap = True
    return ob


def dsec(px):
    if px <= 418.0:
        t = min(1.0, max(0.0, (px - 413.0) / 5.0))
        return 0.10 + (spec.mid08_depth(418.0) - 0.10) * t
    return spec.mid08_depth(px)

def ztop_of(px):
    if px <= 413.0:
        return ZFRONT_TOP
    if px < 491.0:
        t = (px - 413.0) / 78.0
        return ZFRONT_TOP + (ZT - ZFRONT_TOP) * t
    if px <= 611.5:
        return ZT
    t = min(1.0, (px - 611.5) / 5.0)
    return ZT + (ZREAR_TOP - ZT) * t

def px_of_y(y):
    return 64.0 + (y + 23.0) / 46.0 * 834.0

def base_px(px):
    d = dsec(px); zt = ztop_of(px)
    P = {}
    P['d'] = d; P['zt'] = zt
    P['p1'] = (XO - d, zt - LIP)
    P['p2'] = (XO - K_Z * d, zt)
    P['p3'] = (XO, ZSH)
    P['p4'] = (XO, ZKN)
    P['p5'] = (XO - K_L * d, ZB5)
    P['p6'] = (XO - K_B * d, ZP6)
    P['p7'] = (XO - K_B * d, ZP7)
    P['p0'] = (XO - d, zt - 2.0 * LIP)
    return P

def offset_path(pts, t):
    n = len(pts)
    if n < 2:
        return list(pts)
    segs = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dz = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-9:
            L = 1e-9
        segs.append((dz / L, -dx / L))
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            nx, nz = segs[0]
        elif i == n - 1:
            nx, nz = segs[-1]
        else:
            ax, az = segs[i - 1]; bx, bz = segs[i]
            sx, sy = ax + bx, az + bz
            L = math.hypot(sx, sy)
            if L < 1e-9:
                nx, nz = ax, az
            else:
                nx, nz = sx / L, sy / L
                c = nx * ax + nz * az
                if abs(c) > 1e-6:
                    nx /= c; nz /= c
        out.append((p[0] + nx * t, p[1] + nz * t))
    return out

def sec_top(px):
    P = base_px(px); p1, p2 = P['p1'], P['p2']
    p2i = (p2[0], p2[1] - T)
    return [p1, p2, p2i, P['p0']]

def sec_slope(px, head=False):
    P = base_px(px); p2, p3 = P['p2'], P['p3']
    pm = (p3[0] + (p2[0] - p3[0]) * 0.42, p3[1] + (p2[1] - p3[1]) * 0.42)
    inn = offset_path([p2, pm, p3], T)
    if head:
        rf = min(1.0, max(0.0, (px - 428.0) / 14.0))
        if rf <= 0.0:
            p2o, pmo, p3o = p2, pm, p3
        else:
            outr = offset_path([p2, pm, p3], -T * rf)
            p2o = (min(outr[0][0], XO), outr[0][1])
            pmo = (min(outr[1][0], XO), outr[1][1])
            p3o = p3
    else:
        p2o, pmo, p3o = p2, pm, p3
    return [p3o, pmo, p2o, inn[0], inn[1], inn[2]]

def sec_band(px):
    P = base_px(px); p4, p5 = P['p4'], P['p5']
    inn = offset_path([p4, p5], T)
    return [p4, p5, inn[1], inn[0]]

def sec_lowlip(px):
    P = base_px(px); p4, p5, p6, p7 = P['p4'], P['p5'], P['p6'], P['p7']
    inn = offset_path([p4, p5], T)
    return [p5, p6, p7, inn[1]]

def sec_liner(px):
    P = base_px(px); p0 = P['p0']; p7 = P['p7']
    p2, p3, p4, p5 = P['p2'], P['p3'], P['p4'], P['p5']
    pm = (p3[0] + (p2[0] - p3[0]) * 0.42, p3[1] + (p2[1] - p3[1]) * 0.42)
    sl = offset_path([p2, pm, p3], T)
    bd = offset_path([p4, p5], T)
    contour = [p0, sl[0], sl[1], sl[2], bd[0], bd[1], p7]
    a = offset_path(contour, 0.03)
    b = offset_path(contour, 0.08)
    return a + b[::-1]

STATIONS = [413.0, 418.0, 421.0, 424.0, 427.0, 430.0, 433.0, 436.0, 440.0, 444.0,
            448.0, 452.0, 456.0, 460.0, 464.0, 468.0, 472.0, 476.0, 480.0, 484.0,
            488.0, 492.0, 496.0, 500.0, 503.0]
STATIONS_R = [503.0, 505.0, 508.0, 514.0, 523.0, 532.0, 541.0, 550.0, 559.0, 568.0,
              577.0, 586.0, 595.0, 604.0, 611.5, 616.5]

def build_top(col):
    sb = SB()
    st = [(ypx(px), sec_top(px)) for px in STATIONS + STATIONS_R[1:]]
    loft(sb, st, OR)
    return _finish('MID08_shell_top', sb, col, 0.010)

def build_slope_head(col):
    sb = SB()
    st = [(ypx(px), sec_slope(px, True)) for px in STATIONS]
    loft(sb, st, OR, cap0=False, cap1=False)
    for (y, sec) in (st[0], st[-1]):
        A = [(x, y, z) for x, z in sec]
        sb.face([A[0], A[1], A[4], A[5]], OR)
        sb.face([A[1], A[2], A[3], A[4]], OR)
    return _finish('MID08_shell_head', sb, col, 0.0)

def slope_frame():
    du = math.hypot(XO - K_Z * 1.708, ZT - ZSH)
    uh = ((XO - K_Z * 1.708) - XO, ZT - ZSH)
    uh = (uh[0] / du, uh[1] / du)
    # direction shoulder -> crest; nh outward (away from shell material)
    return (XO, ZSH), uh, (uh[1], -uh[0]), du

def slope_pt(u, y, n):
    O, uh, nh, du = slope_frame()
    return (O[0] + uh[0] * u + nh[0] * n, y, O[1] + uh[1] * u + nh[1] * n)

def build_slope_rear(col):
    O, uh, nh, du = slope_frame()
    Ya = YHR; Yb = Y1
    Yc = ypx(611.5)
    uc = (ztop_of(611.5) - ZSH) / (ZT - ZSH) * du
    ub = (ztop_of(616.5) - ZSH) / (ZT - ZSH) * du
    Yd0 = ypx(562.0); Yd1 = ypx(597.0)
    ztop_win = spec.front_z(518.0)
    uw = (ztop_win - ZSH) / (ZT - ZSH) * du
    poly_full = [(0.0, Ya), (du, Ya), (du, Yc), (ub, Yb), (0.0, Yb)]
    poly_out = [(0.0, Ya), (du, Ya), (du, Yc), (ub, Yb), (0.0, Yb),
                (0.0, Yd1), (uw, Yd1), (uw, Yd0), (0.0, Yd0)]
    sb = SB()
    def emit(poly, n0, n1, mat):
        A = [slope_pt(u, y, n0) for u, y in poly]
        B = [slope_pt(u, y, n1) for u, y in poly]
        for (a, b, c) in ear_clip(poly):
            sb.face([A[a], A[b], A[c]], mat)
            sb.face([B[a], B[b], B[c]][::-1], mat)
        m = len(poly)
        for i in range(m):
            j = (i + 1) % m
            sb.face([A[i], A[j], B[j], B[i]], mat)
    emit(poly_full, -T, -0.0505, OR)
    emit(poly_full, -0.0495, 0.0, OR)
    ob = _finish('MID08_shell_slope', sb, col, 0.0)
    return ob

def build_face_up(col):
    z0 = ZS + 0.015; z1 = ZSH
    zdo = 1.240
    sb = SB()
    box(sb, XO - T, XO - 0.0505, Y0F, Y1, z0, z1, OR)
    box(sb, XO - 0.0495, XO, Y0F, Y1, z0, zdo - 0.0005, OR)
    box(sb, XO - 0.0495, XO, Y0F, ypx(562.0), zdo + 0.0005, z1, OR)
    box(sb, XO - 0.0495, XO, ypx(597.0), Y1, zdo + 0.0005, z1, OR)
    cut = [((0.0, Y0F, ZS + 0.30), (0.0, -1.0, -1.0))]
    return _finish('MID08_shell_face_up', sb, col, 0.008, cut=cut)

def build_face_lo(col):
    z0 = ZKN + 0.015; z1 = ZS - 0.015
    sb = SB()
    box(sb, XO - T, XO, Y0F, Y1, z0, z1, OR)
    cut = [((0.0, Y0F, ZS - 0.30), (0.0, -1.0, 1.0))]
    return _finish('MID08_shell_face_lo', sb, col, 0.008, cut=cut)

ZREC_B = spec.z_of_px(640.0)

def band_inner(X, z, d):
    L = math.hypot(ZB5 - ZKN, K_L * d)
    return (X + (ZB5 - ZKN) / L * T, z + (K_L * d) / L * T)

def band_x(y, z):
    d = dsec(px_of_y(y))
    f = K_L * max(0.0, min(1.0, (ZKN - z) / (ZKN - ZB5)))
    return XO - f * d, d

def band_surface(y, z):
    X, d = band_x(y, z)
    xi, zi = band_inner(X, z, d)
    return (X, y, z), (xi, y, zi)

def build_band_front(col):
    Yr0 = ypx(414.0); Yr1 = ypx(464.0)
    y0 = Y0F; yj = YJOG - 0.015
    zrs = [ZKN - 0.015, ZBAND, ZREC_B, ZB5]
    def yjog(z):
        return yj + min(0.6, max(0.0, ZBAND - z))
    rows = 4; cols = 4
    Ys = [[y0, Yr0, Yr1, yjog(zrs[i])] for i in range(rows)]
    filled = set((i, j) for i in range(rows - 1) for j in range(cols - 1) if (i, j) != (1, 1))
    sb = SB()
    for (i, j) in sorted(filled):
        z0 = zrs[i]; z1 = zrs[i + 1]
        ya0 = Ys[i][j]; ya1 = Ys[i][j + 1]; yb0 = Ys[i + 1][j]; yb1 = Ys[i + 1][j + 1]
        q = [band_surface(y, z) for (y, z) in ((ya0, z0), (ya1, z0), (yb1, z1), (yb0, z1))]
        outer = [p[0] for p in q]; inner = [p[1] for p in q]
        sb.face(outer, OR); sb.face(inner[::-1], OR)
        if (i - 1, j) not in filled: sb.face([outer[0], outer[1], inner[1], inner[0]], GU)
        if (i + 1, j) not in filled: sb.face([outer[3], outer[2], inner[2], inner[3]], GU)
        if (i, j + 1) not in filled: sb.face([outer[1], outer[2], inner[2], inner[1]], GU)
        if (i, j - 1) not in filled: sb.face([outer[0], outer[3], inner[3], inner[0]], GU)
    return _finish('MID08_shell_band_f', sb, col, 0.006)

def build_band_rear(col):
    yj = YJOG + 0.015
    zrs = [ZKN - 0.015, ZBAND, ZREC_B, ZB5]
    def yjog(z):
        return yj + min(0.6, max(0.0, ZBAND - z))
    rows = 4; cols = 2
    Ys = [[yjog(zrs[i]), Y1] for i in range(rows)]
    filled = set((i, j) for i in range(rows - 1) for j in range(cols - 1))
    sb = SB()
    for (i, j) in sorted(filled):
        z0 = zrs[i]; z1 = zrs[i + 1]
        ya0 = Ys[i][j]; ya1 = Ys[i][j + 1]
        yb0 = Ys[i + 1][j]; yb1 = Ys[i + 1][j + 1]
        q = [band_surface(y, z) for (y, z) in ((ya0, z0), (ya1, z0), (yb1, z1), (yb0, z1))]
        outer = [p[0] for p in q]; inner = [p[1] for p in q]
        sb.face(outer, OR); sb.face(inner[::-1], OR)
        if (i - 1, j) not in filled: sb.face([outer[0], outer[1], inner[1], inner[0]], GU)
        if (i + 1, j) not in filled: sb.face([outer[3], outer[2], inner[2], inner[3]], GU)
        if (i, j + 1) not in filled: sb.face([outer[1], outer[2], inner[2], inner[1]], GU)
        if (i, j - 1) not in filled: sb.face([outer[0], outer[3], inner[3], inner[0]], GU)
    ob = _finish('MID08_shell_band_r', sb, col, 0.006)
    _bisect(ob, [((0.0, Y1 - 0.35, ZB5), (0.0, 1.0, -1.0))])
    return ob

def build_lowlip(col):
    sb = SB()
    st = [(ypx(px), sec_lowlip(px)) for px in STATIONS + STATIONS_R[1:]]
    loft(sb, st, OR)
    ob = _finish('MID08_shell_lowlip', sb, col, 0.008)
    _bisect(ob, [((0.0, Y1 - 0.35, ZB5), (0.0, 1.0, -1.0))])
    return ob

def build_hatch(col):
    # face door (sunk 0.02 in a 0.05 pocket) + slope door frame + window
    make = _mats()
    sb = SB()
    Yd0 = ypx(562.0); Yd1 = ypx(597.0)
    y0 = Yd0 + 0.012; y1 = Yd1 - 0.012
    z0 = 1.252; z1 = ZSH - 0.010
    box(sb, XO - 0.051, XO - 0.049, Yd0 - 0.012, Yd1 + 0.012, 1.238, ZSH - 0.004, BK)
    box(sb, XO - 0.050, XO - 0.020, y0, y1, z0, z1, OR)
    # small square + two slots on the face door
    box(sb, XO - 0.019, XO - 0.012, 5.18, 5.34, 1.38, 1.52, GU)
    box(sb, XO - 0.019, XO - 0.016, 4.90, 4.95, 1.30, 1.72, BK)
    box(sb, XO - 0.019, XO - 0.016, 5.80, 5.85, 1.30, 1.72, BK)
    # slope door frame
    O, uh, nh, du = slope_frame()
    Yd0b = Yd0 + 0.012; Yd1b = Yd1 - 0.012
    uw = (spec.front_z(518.0) - ZSH) / (ZT - ZSH) * du
    wu0 = 0.14; wu1 = 0.85
    Yw0 = spec.y_of(spec.t_of_px(563.0)); Yw1 = spec.y_of(spec.t_of_px(595.0))
    def sbox(u0, u1, ya, yb, n0, n1, mat):
        uv = [(u0, ya), (u1, ya), (u1, yb), (u0, yb)]
        A = [slope_pt(u, y, n0) for u, y in uv]
        B = [slope_pt(u, y, n1) for u, y in uv]
        sb.face(A, mat)
        sb.face(B[::-1], mat)
        for i in range(4):
            j = (i + 1) % 4
            sb.face([A[i], A[j], B[j], B[i]], mat)
    ua = 0.10; ub = 0.89
    sbox(0.0, ua - 0.0006, Yd0b, Yd1b, -0.05, -0.02, OR)
    sbox(ub + 0.0006, uw, Yd0b, Yd1b, -0.05, -0.02, OR)
    sbox(ua, ub, Yd0b, Yw0 - 0.021, -0.05, -0.02, OR)
    sbox(ua, ub, Yw1 + 0.021, Yd1b, -0.05, -0.02, OR)
    sbox(ua - 0.02, ub + 0.02, Yw0 - 0.04, Yw1 + 0.04, -0.049, -0.043, BK)
    sbox(ua - 0.045, ua, Yw0 - 0.05, Yw1 + 0.05, -0.028, 0.004, GU)
    sbox(ub, ub + 0.045, Yw0 - 0.05, Yw1 + 0.05, -0.028, 0.004, GU)
    sbox(ua + 0.0006, ub - 0.0006, Yw0 - 0.05, Yw0 - 0.01, -0.028, 0.004, GU)
    sbox(ua + 0.0006, ub - 0.0006, Yw1 + 0.01, Yw1 + 0.05, -0.028, 0.004, GU)
    return _finish('MID08_hatch', sb, col, 0.0)

def build_seams(col):
    sb = SB()
    # stripe seam backing on the face
    box(sb, XO - T, XO - 0.04, Y0F + 0.32, Y1, ZS - 0.020, ZS + 0.020, GU)
    # knuckle/band seam backing
    box(sb, XO - T - 0.02, XO - 0.010, Y0F, Y1, ZKN - 0.05, ZKN + 0.05, GU)
    # triangular notch at the band jog (surface patch on the band)
    tri = [(YJOG + 0.02, ZBAND - 0.005), (YJOG + 0.61, ZBAND - 0.005), (YJOG + 0.61, ZBAND - 0.60)]
    A = []
    for (y, z) in tri:
        p, _ = band_surface(y, z)
        A.append((p[0] - 0.004, y, z))
    B = [(x + 0.008, y, z) for (x, y, z) in A]
    sb.face(A, GU); sb.face(B[::-1], GU)
    for i in range(3):
        j = (i + 1) % 3
        sb.face([A[i], A[j], B[j], B[i]], GU)
    # band groove at y618 (closed thin strip)
    grooves = []
    for px in (413.0, 505.0, 616.5):
        y = ypx(px)
        p, _ = band_surface(y, ZBAND)
        q, _ = band_surface(y, ZBAND - 0.012)
        sec = [(p[0] + 0.0016, p[2] - 0.0011), (q[0] + 0.0016, q[2] - 0.0011),
               (q[0] - 0.0016, q[2] + 0.0011), (p[0] - 0.0016, p[2] + 0.0011)]
        grooves.append((y, sec))
    loft(sb, grooves, GU)
    return _finish('MID08_seams', sb, col, 0.0)


def sec_full(px):
    P = base_px(px); p0, p1, p2, p3, p4, p5, p6, p7 = P['p0'], P['p1'], P['p2'], P['p3'], P['p4'], P['p5'], P['p6'], P['p7']
    pm = (p3[0] + (p2[0] - p3[0]) * 0.42, p3[1] + (p2[1] - p3[1]) * 0.42)
    top = offset_path([p1, p2], T)
    sl = offset_path([p2, pm, p3], T)
    bd = offset_path([p4, p5], T)
    outer = [p1, p2, pm, p3, p4, p5, p6]
    inner = [p7, bd[1], bd[0], sl[2], sl[1], sl[0], p0]
    return outer + inner

def build_cap(col):
    zt0 = 4.284; zb0 = spec.z_of_px(638.0)
    base = sec_full(600.0)
    Yta = ypx(656.0); Ytl = ypx(666.0)
    Ybb = ypx(653.0); Ybl = ypx(666.0)
    zt2 = spec.z_of_px(524.0); zb2 = spec.z_of_px(620.0)
    sb = SB()
    st = []
    for px in (637.0, 645.0, 650.0, 653.0, 656.0, 660.0, 663.0, 666.0):
        y = ypx(px)
        if y <= Yta:
            zt = zt0
        else:
            zt = zt0 + (y - Yta) / (Ytl - Yta) * (zt2 - zt0)
        if y <= Ybb:
            zb = zb0
        else:
            zb = zb0 + (y - Ybb) / (Ybl - Ybb) * (zb2 - zb0)
        sec = [(x, zb + (z - ZB5) * (zt - zb) / (ZT - ZB5)) for x, z in base]
        st.append((y, sec))
    loft(sb, st, OR)
    return _finish('MID08_cap', sb, col, 0.010)

def build_cap_marks(col):
    sb = SB()
    y0 = YC0 + 0.03; y1 = YC0 + 0.36
    z0 = 0.62; z1 = 2.72
    n = 9
    h = (z1 - z0) / n
    for i in range(n):
        za = z0 + i * h; zb = za + h
        za2 = za + 0.001; zb2 = zb - 0.001
        if zb2 <= za2:
            continue
        poly = [(y0, za2), (y1, za2 + 0.16), (y1, zb2 + 0.16), (y0, zb2)]
        prism_x(sb, poly, XO + 0.001, XO + 0.004, WH if i % 2 == 0 else GU)
    box(sb, XO + 0.001, XO + 0.004, 8.95, 9.35, -0.95, -0.72, LG)
    box(sb, XO + 0.001, XO + 0.004, 9.55, 9.85, -0.55, -0.42, BK)
    box(sb, XO + 0.001, XO + 0.004, 8.85, 9.0, 1.3, 1.5, BK)
    return _finish('MID08_cap_marks', sb, col, 0.0)

def build_neck(col):
    sb = SB()
    ye = YC0 - 0.10
    box(sb, 7.26, 7.48, Y1, ye, 1.98, 2.20, GU)
    box(sb, 7.26, 7.48, Y1, ye, -0.92, -0.70, GU)
    box(sb, 7.08, 8.02, ye, YC0 - 0.02, -1.55, 2.65, GU)
    box(sb, 7.52, 7.74, Y1 + 0.05, ye, -1.55, 2.65, GU)
    box(sb, 7.26, 7.48, Y1 + 0.02, Y1 + 0.16, 1.90, 2.28, GU)
    box(sb, 7.26, 7.48, Y1 + 0.02, Y1 + 0.16, -1.00, -0.62, GU)
    return _finish('MID08_neck', sb, col, 0.008)

def build_bosses(col):
    sb = SB()
    rows = [(0.76, 1.02, [2.30, 4.90, 7.50]), (-1.44, -1.18, [2.30, 7.50])]
    for z0, z1, ys in rows:
        for yc in ys:
            box(sb, XO - 0.002, XO + 0.085, yc - 0.16, yc + 0.16, z0, z1, OR)
            box(sb, XO + 0.086, XO + 0.092, yc - 0.10, yc + 0.10, z0 + 0.05, z1 - 0.05, GU)
    return _finish('MID08_bosses', sb, col, 0.0)

def build_guard(col):
    sb = SB()
    z0 = ZB5; z1 = ZB5 + 0.24
    box(sb, 7.55, 8.80, Y0B, Y0F + 0.14, z0, z1, OR)
    box(sb, 8.15, 8.79, Y0F + 0.14, YJOG, z0, z0 + 0.06, OR)
    return _finish('MID08_guard', sb, col, 0.006)

def clip_poly_z(poly, zmin, zmax):
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        ia = zmin - 1e-9 <= a[1] <= zmax + 1e-9
        ib = zmin - 1e-9 <= b[1] <= zmax + 1e-9
        if ia:
            out.append(a)
        if ia != ib:
            if b[1] < zmin:
                zb = zmin
            elif b[1] > zmax:
                zb = zmax
            else:
                zb = b[1]
            if abs(b[1] - a[1]) > 1e-12:
                t = (zb - a[1]) / (b[1] - a[1])
                if 0.0 <= t <= 1.0:
                    out.append((a[0] + (b[0] - a[0]) * t, zb))
    if len(out) >= 3:
        return out
    return []

def chev_poly(A, B, w):
    dy = B[0] - A[0]; dz = B[1] - A[1]
    L = math.hypot(dy, dz)
    nx = -dz / L; nz = dy / L
    return [(A[0] + nx * w, A[1] + nz * w), (B[0] + nx * w, B[1] + nz * w),
            (B[0] - nx * w, B[1] - nz * w), (A[0] - nx * w, A[1] - nz * w)]

def build_stripes(col):
    sb = SB()
    y0 = Y0F + 0.40; y1 = YSTR1
    n = 11
    pitch = (y1 - y0) / n
    w = 0.062
    top = ZS + 0.35
    bot = ZS - 0.35
    t0 = 0.020 / 0.35
    for i in range(n):
        yv = y0 + i * pitch
        ya = yv + pitch * 0.62
        for apex, end, zgap in (((ya, ZS), (yv, top), ZS + 0.020), ((ya + 0.002, ZS), (yv, bot), ZS - 0.020)):
            ax = apex[0] + (end[0] - apex[0]) * t0
            az = zgap
            dx = end[0] - ax; dz = end[1] - az
            L = math.hypot(dx, dz)
            nx = -dz / L * w; nz = dx / L * w
            poly = [(ax + nx, az + nz), (end[0] + nx, end[1] + nz),
                    (end[0] - nx, end[1] - nz), (ax - nx, az - nz)]
            prism_x(sb, poly, XO + 0.001, XO + 0.004, WH)
    return _finish('MID08_stripes', sb, col, 0.0)

def _digit_back(Y0, Y1, Z0, Z1):
    sb = SB()
    box(sb, XO - 0.004, XO + 0.0005, Y0 - 0.02, Y1 + 0.02, Z0 - 0.02, Z1 + 0.02, BK)
    return sb

def build_number(col):
    sb = SB()
    z0, z1 = -1.39, 0.10
    yy0 = 3.23; w = 1.20; gap = 0.18
    t = 0.24
    xb0 = XO + 0.0005; xb1 = XO + 0.0025
    xw0 = XO + 0.0025; xw1 = XO + 0.006
    g0 = yy0
    # 0 counters show the orange face
    # 0 strokes
    box(sb, xw0, xw1, g0, g0 + t, z0 + 0.0005, z1 - 0.0005, WH)
    box(sb, xw0, xw1, g0 + w - t, g0 + w, z0 + 0.0005, z1 - 0.0005, WH)
    box(sb, xw0, xw1, g0 + t + 0.0005, g0 + w - t - 0.0005, z1 - t, z1, WH)
    box(sb, xw0, xw1, g0 + t + 0.0005, g0 + w - t - 0.0005, z0, z0 + t, WH)
    yA = g0 + t + 0.02; yB = g0 + w - t - 0.02
    zA = z0 + t + 0.02; zB = z1 - t - 0.02
    dy = yB - yA; dz = zB - zA
    L = math.hypot(dy, dz); nx = -dz / L * 0.085; nz = dy / L * 0.085
    prism_x(sb, [(yA + nx, zA + nz), (yB + nx, zB + nz), (yB - nx, zB - nz), (yA - nx, zA - nz)], xw0, xw1, WH)
    # 8
    g1 = yy0 + w + gap
    zm = 0.5 * (z0 + z1)
    box(sb, xw0, xw1, g1, g1 + t, z0 + 0.0005, z1 - 0.0005, WH)
    box(sb, xw0, xw1, g1 + w - t, g1 + w, z0 + 0.0005, z1 - 0.0005, WH)
    box(sb, xw0, xw1, g1 + t + 0.0005, g1 + w - t - 0.0005, z1 - t, z1, WH)
    box(sb, xw0, xw1, g1 + t + 0.0005, g1 + w - t - 0.0005, z0, z0 + t, WH)
    box(sb, xw0, xw1, g1 + t + 0.0005, g1 + w - t - 0.0005, zm - 0.055, zm + 0.055, WH)
    # dot before 08
    box(sb, xw0, xw1, yy0 - 0.30, yy0 - 0.20, -1.10, -1.00, WH)
    return _finish('MID08_number', sb, col, 0.0)

def build_marks(col):
    sb = SB()
    def label(y, z, wy, wz):
        box(sb, XO + 0.0005, XO + 0.003, y - wy * 0.5, y + wy * 0.5, z - wz * 0.5, z + wz * 0.5, LG)
        box(sb, XO + 0.0035, XO + 0.006, y - wy * 0.5 - 0.02, y - wy * 0.5, z - wz * 0.5 - 0.02, z + wz * 0.5 + 0.02, GU)
        box(sb, XO + 0.0035, XO + 0.006, y + wy * 0.5, y + wy * 0.5 + 0.02, z - wz * 0.5 - 0.02, z + wz * 0.5 + 0.02, GU)
        box(sb, XO + 0.0035, XO + 0.006, y - wy * 0.5 + 0.0005, y + wy * 0.5 - 0.0005, z + wz * 0.5, z + wz * 0.5 + 0.02, GU)
        box(sb, XO + 0.0035, XO + 0.006, y - wy * 0.5 + 0.0005, y + wy * 0.5 - 0.0005, z - wz * 0.5 - 0.02, z - wz * 0.5, GU)
    label(ypx(430.0), spec.z_of_px(600.0), 0.42, 0.15)
    label(ypx(600.0), spec.z_of_px(607.0), 0.44, 0.13)
    label(ypx(612.0), 1.20, 0.38, 0.12)
    label(ypx(455.0), spec.z_of_px(530.0), 0.30, 0.11)
    # vent
    yv = ypx(608.0); zv = spec.z_of_px(536.0)
    box(sb, XO + 0.0005, XO + 0.004, yv - 0.30, yv + 0.30, zv - 0.08, zv + 0.08, GU)
    for k in range(4):
        box(sb, XO + 0.004, XO + 0.0048, yv - 0.27, yv + 0.27, zv - 0.065 + k * 0.032, zv - 0.050 + k * 0.032, BK)
    # small white dot near front
    box(sb, XO + 0.001, XO + 0.004, ypx(445.0) - 0.035, ypx(445.0) + 0.035, spec.z_of_px(560.0) - 0.035, spec.z_of_px(560.0) + 0.035, WH)
    return _finish('MID08_marks', sb, col, 0.0)

def build_detail_lines(col):
    sb = SB()
    yl = Y0F + 0.30
    box(sb, XO, XO + 0.004, yl - 0.005, yl + 0.005, ZKN + 0.05, ZSH - 0.05, GU)
    # diagonal line on upper slope, parallel to front slant
    O, uh, nh, du = slope_frame()
    ya = ypx(480.0); yb = ypx(555.0)
    z0 = 3.02
    pts = []
    for y in (ya, yb):
        z = z0 + (y - ya) * (ZT - ZFRONT_TOP) / (ypx(491.0) - Y0F)
        u = (z - ZSH) / (ZT - ZSH) * du
        pts.append((u, y))
    for (u0, y0_), (u1, y1_) in [(pts[0], pts[1])]:
        A = [slope_pt(u0 - 0.006, y0_, 0.004), slope_pt(u0 + 0.006, y0_, 0.004),
             slope_pt(u1 + 0.006, y1_, 0.004), slope_pt(u1 - 0.006, y1_, 0.004)]
        B = [slope_pt(u0 - 0.006, y0_, 0.0), slope_pt(u0 + 0.006, y0_, 0.0),
             slope_pt(u1 + 0.006, y1_, 0.0), slope_pt(u1 - 0.006, y1_, 0.0)]
        sb.face(A, GU); sb.face(B[::-1], GU)
        for i in range(4):
            j = (i + 1) % 4
            sb.face([A[i], A[j], B[j], B[i]], GU)
    return _finish('MID08_lines', sb, col, 0.0)

def build_lamps(col):
    sb = SB()
    for yc in (ypx(620.0), ypx(628.0)):
        box(sb, 8.20, 8.44, yc - 0.10, yc + 0.10, ZT - 0.02, ZT + 0.03, GU)
        cyl = [(8.32 + 0.065 * math.cos(2 * math.pi * k / 16), yc + 0.065 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
        A = [(x, y, ZT + 0.03) for x, y in cyl]
        B = [(x, y, ZT + 0.095) for x, y in cyl]
        sb.face(A[::-1], RL); sb.face(B, RL)
        for k in range(16):
            k2 = (k + 1) % 16
            sb.face([A[k], A[k2], B[k2], B[k]], RL)
    return _finish('MID08_lamps', sb, col, 0.004)


def cyl_y(sb, x, z, y0, y1, r, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x + r * math.cos(a), y0, z + r * math.sin(a)))
        B.append((x + r * math.cos(a), y1, z + r * math.sin(a)))
    sb.face(A[::-1], mat); sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.face([A[k], A[k2], B[k2], B[k]], mat)

def cyl_x(sb, y, z, x0, x1, r, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((x0, y + r * math.cos(a), z + r * math.sin(a)))
        B.append((x1, y + r * math.cos(a), z + r * math.sin(a)))
    sb.face(A[::-1], mat); sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.face([A[k], A[k2], B[k2], B[k]], mat)

def plate_x_grid(sb, x0, x1, ys, zs, holes, mat):
    for i in range(len(ys) - 1):
        for j in range(len(zs) - 1):
            yc = 0.5 * (ys[i] + ys[i + 1]); zc = 0.5 * (zs[j] + zs[j + 1])
            skip = False
            for (hy0, hy1, hz0, hz1) in holes:
                if hy0 < yc < hy1 and hz0 < zc < hz1:
                    skip = True
                    break
            if not skip:
                g = 0.0004
                box(sb, x0 + g, x1 - g, ys[i] + g, ys[i + 1] - g, zs[j] + g, zs[j + 1] - g, mat)

YBAY0 = ypx(505.0)
YBAY1 = Y1 - 0.03
X_BBACK = XO - 0.2308 * 1.708
X_BFRONT = XO - 0.8462 * 1.708
ZBT = spec.front_z(539.0); ZBB = spec.front_z(614.0)
ZFT = spec.front_z(545.0); ZFB = spec.front_z(608.0)
ZC1 = (spec.front_z(551.0), spec.front_z(566.0))
ZC2 = (spec.front_z(587.0), spec.front_z(604.0))
YC1 = YBAY0 + 1.5; YC2 = YBAY0 + 5.1

def inner_contour(px):
    P = base_px(px); p0 = P['p0']; p7 = P['p7']
    p2, p3, p4, p5 = P['p2'], P['p3'], P['p4'], P['p5']
    pm = (p3[0] + (p2[0] - p3[0]) * 0.42, p3[1] + (p2[1] - p3[1]) * 0.42)
    sl = offset_path([p2, pm, p3], T)
    bd = offset_path([p4, p5], T)
    return [p0, sl[0], sl[1], sl[2], bd[0], bd[1], p7]

def build_liner(col):
    sb = SB()
    st = [(ypx(px), sec_liner(px)) for px in STATIONS[1:] + STATIONS_R[1:]]
    loft(sb, st, GU)
    return _finish('MID08_liner', sb, col, 0.006)

def build_bay(col):
    sb = SB()
    xf0 = X_BFRONT - 0.10; xf1 = X_BFRONT + 0.10
    # back wall base + front layer with cell holes
    box(sb, X_BBACK - 0.079, X_BBACK, YBAY0, YBAY1, ZBB, ZBT, GU)
    ys = [YBAY0, YC1 - 0.70, YC1 + 0.70, YC2 - 0.70, YC2 + 0.70, YBAY1]
    zs = sorted([ZBB, min(ZC1), max(ZC1), min(ZC2), max(ZC2), ZBT])
    holes = [(YC1 - 0.70, YC1 + 0.70, min(ZC1), max(ZC1)), (YC1 - 0.70, YC1 + 0.70, min(ZC2), max(ZC2)),
             (YC2 - 0.70, YC2 + 0.70, min(ZC1), max(ZC1)), (YC2 - 0.70, YC2 + 0.70, min(ZC2), max(ZC2))]
    plate_x_grid(sb, X_BBACK - 0.16, X_BBACK - 0.0805, ys, zs, holes, GU)
    # cell parts
    for yc in (YC1, YC2):
        for (za, zb) in (ZC1, ZC2):
            z0 = min(za, zb); z1 = max(za, zb)
            box(sb, X_BBACK - 0.22, X_BBACK - 0.10, yc - 0.38, yc + 0.02, z0 + 0.14, z0 + 0.36, GU)
            cyl_x(sb, yc + 0.30, z0 + 0.30, X_BBACK - 0.24, X_BBACK - 0.12, 0.055, 12, BK)
            cyl_x(sb, yc + 0.47, z0 + 0.30, X_BBACK - 0.24, X_BBACK - 0.12, 0.045, 12, GU)
            box(sb, X_BBACK - 0.22, X_BBACK - 0.10, yc - 0.58, yc - 0.40, z0 + 0.55, z0 + 0.72, LG)
    # top / bottom flanges
    prism_y(sb, [(X_BBACK - 0.0005, ZBT), (X_BFRONT, ZFT), (X_BFRONT, ZFT - 0.12), (X_BBACK - 0.0005, ZBT - 0.12)], YBAY0, YBAY1, GU)
    prism_y(sb, [(X_BBACK - 0.0005, ZBB), (X_BFRONT, ZFB), (X_BFRONT, ZFB + 0.12), (X_BBACK - 0.0005, ZBB + 0.12)], YBAY0, YBAY1, GU)
    # front frame posts
    box(sb, xf0, xf1, YBAY0 + 0.0005, YBAY0 + 0.12, ZFB + 0.0005, ZFT - 0.0005, GU)
    box(sb, xf0, xf1, YBAY1 - 0.12, YBAY1 - 0.0005, ZFB + 0.0005, ZFT - 0.0005, GU)
    # louvers on back wall
    for yc in (YC1, YC2):
        for k in range(4):
            z = ZC1[1] - 0.22 - k * 0.26
            quad = [(X_BBACK - 0.16, z + 0.055), (X_BBACK - 0.55, z - 0.005),
                    (X_BBACK - 0.55, z - 0.045), (X_BBACK - 0.16, z + 0.015)]
            prism_y(sb, quad, yc - 0.70, yc + 0.70, GU)
    # vertical struts
    for yr in (2.0, 3.8, 5.6, 7.2):
        box(sb, X_BFRONT + 0.36, X_BFRONT + 0.46, yr - 0.05, yr + 0.05, ZFB, ZFT, GU)
    return _finish('MID08_bay', sb, col, 0.006)

def build_ribs(col):
    sb = SB()
    contour = inner_contour(560.0)
    a = offset_path(contour, 0.085)
    b = offset_path(contour, 0.28)
    poly = a + b[::-1]
    for yr in (2.0, 3.8, 5.6, 7.2):
        prism_y(sb, poly, yr - 0.06, yr + 0.06, GU)
        for zc in (ZBB + 0.10, ZBT - 0.10):
            box(sb, X_BBACK - 0.02, X_BBACK + 0.08, yr - 0.06, yr + 0.06, zc - 0.10, zc + 0.10, GU)
    # upper stringer
    O, uh, nh, du = slope_frame()
    u0 = 0.92; u1 = 1.12; n0 = -0.34; n1 = -0.20
    xz = []
    for (u, n) in ((u0, n0), (u1, n0), (u1, n1), (u0, n1)):
        xz.append((O[0] + u * uh[0] + n * nh[0], O[1] + u * uh[1] + n * nh[1]))
    prism_y(sb, xz, YBAY0, Y1, GU)
    # lower stringer
    p4 = (XO, ZKN); p5 = (XO - K_L * 1.708, ZB5)
    dxx = p5[0] - p4[0]; dzz = p5[1] - p4[1]
    L = math.hypot(dxx, dzz)
    uh2 = (dxx / L, dzz / L)
    nh2 = (-uh2[1], uh2[0])
    xz2 = []
    for (u, n) in ((0.85, -0.34), (1.05, -0.34), (1.05, -0.20), (0.85, -0.20)):
        xz2.append((p4[0] + u * uh2[0] + n * nh2[0], p4[1] + u * uh2[1] + n * nh2[1]))
    prism_y(sb, xz2, YBAY0, Y1, GU)
    # gussets
    for yr in (2.0, 3.8, 5.6, 7.2):
        prism_y(sb, [(X_BFRONT, ZBB), (X_BFRONT + 0.46, ZBB), (X_BFRONT + 0.46, ZBB - 1.25)], yr - 0.05, yr + 0.05, GU)
    # lip rail
    box(sb, 7.17, 7.31, Y0F, Y1, ZP7 - 0.15, ZP7 + 0.05, GU)
    # stiffener on face inside, segmented
    ys = YBAY0
    while ys < YBAY1 - 0.2:
        ye = min(ys + 0.90, YBAY1)
        box(sb, X_BBACK + 0.10, X_BBACK + 0.18, ys, ye, -1.70, 2.30, GU)
        ys = ye + 0.07
    return _finish('MID08_ribs', sb, col, 0.006)

def build_mounts(col):
    sb = SB()
    for yc in (3.4, 7.0):
        cyl_y(sb, 7.486, 2.709, yc - 0.26, yc + 0.26, 0.255, 24, GU)
        cyl_y(sb, 7.486, 2.709, yc - 0.31, yc - 0.25, 0.30, 24, GU)
        cyl_y(sb, 7.486, 2.709, yc + 0.25, yc + 0.31, 0.30, 24, GU)
        box(sb, 7.36, 7.62, yc - 0.15, yc + 0.15, 1.95, 2.46, GU)
        box(sb, 7.10, 7.30, yc - 0.06, yc + 0.06, 2.90, 3.80, GU)
        box(sb, 8.30, 8.38, yc - 0.06, yc + 0.06, 2.70, 3.25, GU)
    return _finish('MID08_mounts', sb, col, 0.006)

def build_mech(col):
    sb = SB()
    Yr0 = ypx(414.0); Yr1 = ypx(464.0)
    zt = ZBAND; zb = ZREC_B
    n = (-0.817, 0.576)
    def pt(y, z, dep):
        p, _ = band_surface(y, z)
        return (p[0] + n[0] * dep, y, p[2] + n[1] * dep)
    def rect(y0, y1, z0, z1, dep):
        return [pt(y0, z0, dep), pt(y1, z0, dep), pt(y1, z1, dep), pt(y0, z1, dep)]
    A = rect(Yr0 - 0.08, Yr1 + 0.08, zt + 0.08, zb - 0.08, 0.30)
    B = rect(Yr0 - 0.08, Yr1 + 0.08, zt + 0.08, zb - 0.08, 0.42)
    sb.face(A[::-1], GU)
    sb.face(B, GU)
    for i in range(4):
        j = (i + 1) % 4
        sb.face([A[i], A[j], B[j], B[i]], GU)
    yc = (Yr0 + Yr1) * 0.5
    zc = (zt + zb) * 0.5
    ypipe0 = Yr0 + 0.20; ypipe1 = Yr1 - 0.20
    p0 = pt(yc, zc + 0.12, 0.22)
    xc = p0[0]; zpc = p0[2]
    cyl_y(sb, xc, zpc, ypipe0, ypipe1, 0.06, 16, GU)
    cyl_y(sb, xc, zpc, ypipe0 - 0.04, ypipe0 + 0.005, 0.105, 16, GU)
    cyl_y(sb, xc, zpc, ypipe1 - 0.005, ypipe1 + 0.04, 0.105, 16, GU)
    ph = pt(yc, zc - 0.28, 0.30)
    ph2 = pt(yc, zc - 0.28, 0.20)
    for dy in (-0.26, 0.26):
        cyl_x(sb, yc + dy, ph[2], ph[0], ph2[0], 0.032, 10, GU)
    cyl_y(sb, ph2[0], ph[2], yc - 0.26, yc + 0.26, 0.032, 10, GU)
    return _finish('MID08_mech', sb, col, 0.0)

def _hit_mat(ob, idx):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = ob.evaluated_get(dg)
    me = oe.to_mesh()
    if me is None or idx >= len(me.polygons):
        oe.to_mesh_clear()
        return ''
    mi = me.polygons[idx].material_index
    nm = ''
    if me.materials and mi < len(me.materials) and me.materials[mi]:
        nm = me.materials[mi].name
    oe.to_mesh_clear()
    return nm

def _selftest(objs):
    out = {}
    out['objects'] = len(objs)
    mats = set(); bad = []
    for ob in objs:
        if not ob.material_slots:
            bad.append(ob.name)
        for s in ob.material_slots:
            if s.material:
                mats.add(s.material.name)
    out['materials'] = sorted(mats)
    out['no_material'] = bad
    out['stations'] = len(STATIONS) + len(STATIONS_R) - 1
    dep = 0.0; dp = []
    for px in STATIONS:
        if px < 418.0:
            continue
        e = abs(dsec(px) - spec.mid08_depth(px))
        dep = max(dep, e)
        if e > 0.02:
            dp.append((px, round(e, 4)))
    out['depth_err_max'] = round(dep, 5)
    out['depth_err_bad'] = dp
    # section at px 560
    poly = sec_full(560.0)
    pts = [(998, 509), (998, 505), (988, 501), (960, 531), (959, 614), (986, 646), (997, 640), (997, 636)]
    d = dsec(560.0)
    errs = []
    def segd(p, a, b):
        ax, az = a; bx, bz = b; px_, pz_ = p
        dx = bx - ax; dz = bz - az
        L2 = dx * dx + dz * dz
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px_ - ax) * dx + (pz_ - az) * dz) / L2))
        qx = ax + t * dx; qz = az + t * dz
        return math.hypot(px_ - qx, pz_ - qz)
    for (fx, fy) in pts:
        wx = XO - spec.front_frac(fx) * d
        wz = spec.front_z(fy)
        dd = min(segd((wx, wz), poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
        errs.append(round(dd / MPX, 2))
    out['section_err_px'] = errs
    out['section_err_max_px'] = max(errs)
    # openness rays from -X
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); scene = bpy.context.scene
    hits = []
    for z in (0.0, 1.0, 2.9, -1.5):
        ok, loc, nor, idx, hob, mtx = scene.ray_cast(dg, Vector((-50.0, ypx(560.0), z)), Vector((1.0, 0.0, 0.0)))
        hits.append({'z': z, 'hit': (hob.name if hob else None), 'x': (round(loc.x, 3) if ok else None)})
    out['inner_rays'] = hits
    # plan
    shell_names = ['MID08_shell_top', 'MID08_shell_head', 'MID08_shell_slope', 'MID08_shell_face_up',
                   'MID08_shell_face_lo', 'MID08_shell_band_f', 'MID08_shell_band_r', 'MID08_shell_lowlip', 'MID08_cap']
    verts = []
    for nm in shell_names:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        for v in ob.data.vertices:
            verts.append((ob.matrix_world @ v.co))
    plan = []
    for (fx, py) in ((418, 72), (505, 90), (618, 90)):
        Y = ypx(fx)
        exp = XO - (py - 59) * MPX
        cand = [v.x for v in verts if abs(v.y - Y) < 0.10]
        got = min(cand) if cand else None
        plan.append({'px': fx, 'exp_x': round(exp, 3), 'got_x': (round(got, 3) if got is not None else None),
                     'err_px': (round(abs(got - exp) / MPX, 2) if got is not None else None)})
    out['plan_inner'] = plan
    out['plan_outer_max_x'] = round(max((v.x for v in verts), default=0.0), 3)
    mx = (-9.0, '')
    for nm in shell_names:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        for v in ob.data.vertices:
            if v.co.x > mx[0]:
                mx = (v.co.x, nm)
    out['outer_argmax'] = (round(mx[0], 3), mx[1])
    # front-lower dark faces (from +X)
    y0 = ypx(404.0); y1 = ypx(470.0)
    zlo = spec.z_of_px(641.0); zhi = spec.z_of_px(615.0)
    dark = 0; tot = 0; outside = []
    for iy in range(24):
        y = y0 + (y1 - y0) * (iy + 0.5) / 24.0
        for iz in range(12):
            z = zlo + (zhi - zlo) * (iz + 0.5) / 12.0
            ok, loc, nor, idx, hob, mtx = scene.ray_cast(dg, Vector((20.0, y, z)), Vector((-1.0, 0.0, 0.0)))
            if not ok or hob is None:
                continue
            tot += 1
            nm = _hit_mat(hob, idx)
            if nm not in ('M_Orange', ''):
                inrec = (ypx(414.0) <= y <= ypx(464.0)) and (spec.z_of_px(640.0) <= z <= spec.z_of_px(618.0))
                inseam = abs(z - ZBAND) < 0.035 or abs(z - ZS) < 0.035
                dark += 1
                if not inrec and not inseam:
                    outside.append((round(y, 2), round(z, 2), nm))
    out['front_lower'] = {'samples': tot, 'dark': dark, 'dark_outside_recess': len(outside), 'examples': outside[:6]}
    ob = bpy.data.objects.get('MID08_shell_head')
    if ob is not None:
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bad = []
        for f in bm.faces:
            if f.calc_area() < 1e-6:
                bad.append([[round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)] for v in f.verts])
        bm.free()
        out['deg_head'] = bad[:4]
    return out

def build(ctx):
    col = ctx['collection']
    _mats()
    made = []
    for fn in (build_top, build_slope_head, build_slope_rear, build_face_up, build_face_lo,
               build_band_front, build_band_rear, build_lowlip, build_seams, build_hatch,
               build_cap, build_cap_marks, build_neck, build_guard, build_bosses,
               build_stripes, build_number, build_marks, build_detail_lines, build_lamps,
               build_liner, build_bay, build_ribs, build_mounts, build_mech):
        made.append(fn(col))
    st = _selftest([o for o in made if o is not None])
    print('DSH_SELFTEST ' + json.dumps(st, ensure_ascii=False))
    return [o.name for o in made if o is not None]
