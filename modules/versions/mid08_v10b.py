# -*- coding: utf-8 -*-
"""B0 08 侧模块（MID_plate 重做）—— 只提供 build(ctx)。

坐标: 船头 -Y, Z 上, 只建 +X 侧; 外侧面 X = MID08.x_out, 向内深 MID08.depth。
数值全部取自 spec.py（MID08 / STANDARD / HUMAN / BEVEL_TIERS），不手填。
分件顺序（由内到外）: 结构内箱 -> 顶/中/下护带装甲 -> 前端板 -> 凸起叠板 -> 检修盖
  -> 警示 V 纹 -> 08 编号 -> 连接颈 -> 端盖(+端盖警示纹) -> 紧固件 -> 吊装环。
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
SKILL = r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts"
if SKILL not in sys.path:
    sys.path.insert(0, SKILL)
import spec
import parts

# ============================================================ 0. 数值（全部从 spec 读，D011/D012 后）
M = spec.MID08
SD = spec.STANDARD
BT = spec.BEVEL_TIERS
SEG = spec.BEVEL_SEGMENTS

Y0 = spec.y_of(M["t0"]); Y1 = spec.y_of(M["t1"])
YC0 = spec.y_of(M["cap_t0"]); YC1 = spec.y_of(M["cap_t1"])
ZT = M["z_top"]; ZB = M["z_bot"]
XO = M["x_out"]; T = SD["armor_t"]; XI = XO - T; XB = XO - M["depth"]
SM = SD["seam_main"]; SS = SD["seam_sub"]
ZS = M["seam_stripe_z"]; ZBD = M["seam_band_z"]
YSH = M["shoulder_z"]; YLW = M["lower_z"]
TS = math.radians(M["shoulder_tilt"]); TL = math.radians(M["lower_tilt"])
RR = M["top_round_r"]
ZTC = ZT; CAPR = 0.80  # v10: 端盖顶与主体齐平
YB = spec.y_of(M["seam_band_t"])
YRA = spec.y_of(M["raise_t1"]); ZRA = M["raise_zbot"]
HY0 = 3.3645; HY1 = 6.3429  # v8 快照实测（spec hatch_t 已在 D017 改）
HZ0, HZ1 = 1.7499, 3.9535     # v8 快照实测（spec hatch_z 已在 D017 改）
ST0 = spec.y_of(M["stripe_t"][0]); ST1 = spec.y_of(M["stripe_t"][1])
NU0 = spec.y_of(M["num_t"][0]); NU1 = spec.y_of(M["num_t"][1])
NZ0, NZ1 = M["num_z"]
YA = Y0 + T + SM
Z_UP0 = ZS + SM * 0.5; Z_UP1 = YSH - SM * 0.5
Z_MID1 = ZS - SM * 0.5; Z_MID0 = ZBD + SM * 0.5
Z_BAND1 = ZBD - SM * 0.5
Z_RA0 = YSH + 0.20; Z_RA1 = ZT - 0.30
FRONT_RECESS = 0.04; FRONT_W = 0.25; FRONT_CUT = 0.15
# D014 外轮廓（老大绿线）：前缘分段 + 前上长斜切 + 后上切角
YF = spec.y_of(spec.t_of_px(413))          # 主前缘
YFB = spec.y_of(spec.t_of_px(404))         # 下部前凸（护带前端）
YREAR = spec.y_of(spec.t_of_px(616.5))     # 轮廓后缘
SLANT_A = (spec.y_of(spec.t_of_px(413)), spec.z_of_px(524))
SLANT_B = (spec.y_of(spec.t_of_px(491)), spec.z_of_px(504))
REAR_A = (spec.y_of(spec.t_of_px(611.5)), spec.z_of_px(503))
REAR_B = (spec.y_of(spec.t_of_px(616.5)), spec.z_of_px(508))
BUMP_TOP = spec.z_of_px(636)
FRONT_BANDS = [(spec.z_of_px(p1), spec.z_of_px(p0), spec.y_of(spec.t_of_px(px)))
               for (p0, p1, px) in M["front_steps_px"][:-1]]
# D014 前缘台阶（做在侧板前边上，缝位=台阶位）
FO_UP = spec.y_of(spec.t_of_px(415)) - YF      # up 板前缘后退 0.11
FO_MID = 0.0                                    # mid 板前缘 = 主前缘
FO_SHO = 0.0                                    # 肩板前缘 = 主前缘
PANEL_Y0 = YF + T + 0.02                       # 3f: 前端板侧翼收在侧板前边之后，搭接 armor_t
FRAME_Y0 = spec.y_of(spec.MID08["t0"]) + 2.0 * T  # frame 前脸再后移 armor_t，不露 gunmetal

C = spec.CORNER

MATS = ["M_Armor_Orange", "M_Gunmetal_Frame", "M_Steel_Exposed", "M_Decal_Stripe"]
ORANGE, GUN, STEEL, DECAL = 0, 1, 2, 3
MAT_DEF = {
    "M_Armor_Orange":   ((0.4793, 0.1170, 0.0360), 0.15, 0.50),  # sRGB (184,96,54)
    "M_Gunmetal_Frame": ((0.058, 0.058, 0.066), 0.80, 0.38),
    "M_Steel_Exposed":  ((0.44, 0.44, 0.46), 1.00, 0.30),
    "M_Decal_Stripe":   ((0.78, 0.77, 0.74), 0.00, 0.55),
}


def _mats():
    "占位材质（颜色按 MID_PLATE_SPEC 七；Epoch 2 按名字批量替换）"
    out = []
    for name in MATS:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        col, met, rough = MAT_DEF[name]
        if b:
            b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
            b.inputs["Metallic"].default_value = met
            b.inputs["Roughness"].default_value = rough
        m.diffuse_color = (col[0], col[1], col[2], 1.0)
        out.append(m)
    return out

# ============================================================ 1. 网格小工具
def ear_clip(P):
    "简单多边形 (u,v) -> 三角索引（耳切；处理凹多边形，避免 n-gon 三角化越界）"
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
        return (cross(p, a, b) > 1e-12 and cross(p, b, c) > 1e-12 and cross(p, c, a) > 1e-12)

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
    "顶点按坐标(1e-6)焊接的多壳网格收集器；面带材质索引"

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

    def tri_cap(self, pts, mat, plane):
        "按平面投影耳切后补三角面（闭合实体端面）"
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


def c_cut(y, z, dy, dz, s, x0=None, x1=None):
    "在 (y,z) 凸角切 45° 角 s（dy/dz = 材料方向）；返回切角参数"
    d = 2.4 * s + 0.08
    return {
        "co": (0.0, y + dy * s, z),
        "no": (0.0, -dy, -dz),
        "lo": (XB - 1.0 if x0 is None else x0, min(y, y + dy * d), min(z, z + dz * d)),
        "hi": (XO + 1.0 if x1 is None else x1, max(y, y + dy * d), max(z, z + dz * d)),
    }




CH_SIL = C["silhouette"]
CH_PANEL = C["panel"]
CH_COVER = C["cover"]
CH_SMALL = C["small"]


def _line_cut(a, b, extra=0.6):
    "过 a,b 的平面，切除该边前上方一侧（材料在另一侧）"
    dy = b[0] - a[0]
    dz = b[1] - a[1]
    L = math.hypot(dy, dz)
    no = (-dz / L, dy / L)
    return {"co": (0.0, a[0], a[1]), "no": (0.0, no[0], no[1]),
            "lo": (XB - 1.0, min(a[0], b[0]) - extra, min(a[1], b[1]) - extra),
            "hi": (XO + 1.0, max(a[0], b[0]) + extra, max(a[1], b[1]) + extra)}


def front_slant_cut():
    "前上长斜切 (413,524)->(491,504)"
    return _line_cut(SLANT_A, SLANT_B)


def sil_cut_rear():
    "后上切角 (611.5,503)->(616.5,508) + 后下 0.10"
    return [_line_cut(REAR_A, REAR_B)]


def sil_cut_front():
    "前下 0.10 + 前上长斜切"
    return [c_cut(YF, ZB, 1, 1, 0.10), front_slant_cut()]


def _finish(name, sb, col, bevel=0.0, smooth=True, seam_planes=None, rim_pts=None, clamp=True, seg=None, chamfers=None):
    "bevel=板外轮廓/大转折宽度(medium); seam_planes 里的边用 small; rim_pts 围出的口圈用 tiny"
    mats = _mats()
    me = bpy.data.meshes.new(name)
    me.from_pydata(sb.v, [], sb.f)
    if len(me.polygons) != len(sb.f):
        raise RuntimeError("%s: from_pydata 面数不符 %d/%d" % (name, len(me.polygons), len(sb.f)))
    used = sorted(set(sb.fm))
    for g in used:
        me.materials.append(mats[g])
    loc = {g: i for i, g in enumerate(used)}
    for k, p in enumerate(me.polygons):
        p.material_index = loc[sb.fm[k]]
        p.use_smooth = bool(smooth and bevel > 0)
    me.validate(verbose=False)
    me.update()
    if chamfers:
        bm2 = bmesh.new()
        bm2.from_mesh(me)
        for ch in chamfers:
            bmesh.ops.bisect_plane(bm2, geom=list(bm2.verts) + list(bm2.edges) + list(bm2.faces),
                                   dist=1e-6, plane_co=ch["co"], plane_no=ch["no"],
                                   clear_outer=True)
        bnd = [e for e in bm2.edges if len(e.link_faces) == 1]
        if bnd:
            bmesh.ops.holes_fill(bm2, edges=bnd, sides=0)
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        bm2.to_mesh(me)
        bm2.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if bevel > 0:
        if rim_pts:
            vg = ob.vertex_groups.new(name="BEV_RIM")
            ids = [v.index for v in me.vertices
                   if min((v.co - Vector(p)).length for p in rim_pts) < 1e-5]
            vg.add(ids, 1.0, "REPLACE")
        if seam_planes:
            bmw = bmesh.new()
            bmw.from_mesh(me)
            bmw.edges.ensure_lookup_table()
            flags = []
            for e in bmw.edges:
                ok = False
                if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(30.0):
                    c0 = e.verts[0].co
                    c1 = e.verts[1].co
                    for ax, val, tol in seam_planes:
                        if abs(c0[ax] - val) <= tol and abs(c1[ax] - val) <= tol:
                            ok = True
                            break
                flags.append(ok)
            bmw.free()
            att = me.attributes.get("bevel_weight_edge")
            if att is None:
                att = me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
            att.data.foreach_set("value", [1.0 if f else 0.0 for f in flags])
        if rim_pts:
            b = ob.modifiers.new("BEVEL_TINY", "BEVEL")
            b.width = BT["tiny"]
            b.segments = seg or SEG
            b.limit_method = "VGROUP"
            b.vertex_group = "BEV_RIM"
            b.use_clamp_overlap = True
        if seam_planes:
            b = ob.modifiers.new("BEVEL_SMALL", "BEVEL")
            b.width = BT["small"]
            b.segments = seg or SEG
            b.limit_method = "WEIGHT"
            b.use_clamp_overlap = True
        b = ob.modifiers.new("BEVEL_MED", "BEVEL")
        b.width = bevel
        b.segments = seg or SEG
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(40.0)
        b.use_clamp_overlap = clamp
        w = ob.modifiers.new("WEIGHTED_NORMAL", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return ob


def box(sb, x0, x1, y0, y1, z0, z1, mat):
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    sb.face(a[::-1], mat)
    sb.face(b, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(a[i], a[j], b[j], b[i], mat)


def prism_y(sb, pts_xz, y0, y1, mat):
    "XZ 截面沿 Y 拉伸"
    n = len(pts_xz)
    A = [(x, y0, z) for x, z in pts_xz]
    B = [(x, y1, z) for x, z in pts_xz]
    sb.tri_cap(A, mat, "xz")
    sb.tri_cap(B, mat, "xz")
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def prism_z(sb, pts_xy, z0, z1, mat):
    n = len(pts_xy)
    A = [(x, y, z0) for x, y in pts_xy]
    B = [(x, y, z1) for x, y in pts_xy]
    sb.tri_cap(A, mat, "xy")
    sb.tri_cap(B, mat, "xy")
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def plate_x(sb, pts_yz, x0, x1, mat):
    "YZ 截面沿 X 拉伸（标识薄板、格栅片）"
    n = len(pts_yz)
    A = [(x0, y, z) for y, z in pts_yz]
    B = [(x1, y, z) for y, z in pts_yz]
    sb.tri_cap(A, mat, "yz")
    sb.tri_cap(B, mat, "yz")
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def hex_x(sb, y, z, af, x0, x1, mat):
    "M16 六角头（对边 af）"
    r = af * 0.5 / math.cos(math.radians(30.0))
    A, B = [], []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        A.append((x0, y + r * math.cos(a), z + r * math.sin(a)))
        B.append((x1, y + r * math.cos(a), z + r * math.sin(a)))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(6):
        j = (i + 1) % 6
        sb.quad(A[i], A[j], B[j], B[i], mat)


def lathe_x(sb, y, z, rings, seg, mat):
    "沿 X 的回转体：rings=[(r, x)]，两端封口"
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


def pocket_plate_x(sb, x_back, x_front, y0, y1, z0, z1, qy0, qy1, qz0, qz1, depth, mat, matpocket):
    "带矩形凹腔的厚板（检修盖观察窗）；凹腔朝 +X 开"
    ys = [y0, qy0, qy1, y1]
    zs = [z0, qz0, qz1, z1]
    for x, flip, skip_center in ((x_front, False, True), (x_back, True, False)):
        for i in range(3):
            for j in range(3):
                if skip_center and i == 1 and j == 1:
                    continue
                q = [(x, ys[i], zs[j]), (x, ys[i + 1], zs[j]),
                     (x, ys[i + 1], zs[j + 1]), (x, ys[i], zs[j + 1])]
                sb.face(q[::-1] if flip else q, mat)
    for i in range(3):
        sb.face([(x_back, ys[i], z1), (x_front, ys[i], z1), (x_front, ys[i + 1], z1), (x_back, ys[i + 1], z1)], mat)
        sb.face([(x_back, ys[i], z0), (x_front, ys[i], z0), (x_front, ys[i + 1], z0), (x_back, ys[i + 1], z0)], mat)
    for j in range(3):
        sb.face([(x_back, y0, zs[j]), (x_front, y0, zs[j]), (x_front, y0, zs[j + 1]), (x_back, y0, zs[j + 1])], mat)
        sb.face([(x_back, y1, zs[j]), (x_front, y1, zs[j]), (x_front, y1, zs[j + 1]), (x_back, y1, zs[j + 1])], mat)
    corners = [(qy0, qz0), (qy1, qz0), (qy1, qz1), (qy0, qz1)]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        sb.face([(x_front, a[0], a[1]), (x_front - depth, a[0], a[1]),
                 (x_front - depth, b[0], b[1]), (x_front, b[0], b[1])], matpocket)
    sb.face([(x_front - depth, q[0], q[1]) for q in corners[::-1]], matpocket)


def rounded_rect_xy(x0, x1, y0, y1, r, n=6):
    "XY 平面圆角矩形闭合点列（CCW，从前左切点起）"
    pts = [(x0 + r, y0)]
    cs = [(x1 - r, y0 + r, -90.0), (x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 90.0), (x0 + r, y0 + r, 180.0)]
    for cx, cy, a0 in cs:
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if abs(p[0] - pts[-1][0]) > 1e-9 or abs(p[1] - pts[-1][1]) > 1e-9:
                pts.append(p)
    if abs(pts[0][0] - pts[-1][0]) < 1e-9 and abs(pts[0][1] - pts[-1][1]) < 1e-9:
        pts.pop()
    return pts


def offset_convex(poly, d):
    "凸多边形 (y,z) 每边内缩 d，返回同序顶点"
    n = len(poly)
    lines = []
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        dy = b[0] - a[0]; dz = b[1] - a[1]
        L = math.hypot(dy, dz)
        ny, nz = -dz / L, dy / L
        lines.append(((a[0] + ny * d, a[1] + nz * d), (dy / L, dz / L)))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def plate_x_faces(sb, x0, x1, faces, loops, mat):
    "带孔薄板: faces=(y,z) 多边形列表; loops=外/内边界点列（含全部分点，与 faces 边界一致）"
    for pts in faces:
        sb.face([(x1, y, z) for y, z in pts], mat)
        sb.face([(x0, y, z) for y, z in pts[::-1]], mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a = lp[i]
            b = lp[(i + 1) % n]
            sb.quad((x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1]), (x0, a[0], a[1]), mat)


def _clip_half(poly, keep, cut_z):
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ia = keep(a)
        ib = keep(b)
        if ia:
            out.append(a)
        if ia != ib:
            t = (cut_z - a[1]) / (b[1] - a[1])
            out.append((a[0] + (b[0] - a[0]) * t, cut_z))
    return out


def clip_z(poly, zmin, zmax):
    p = _clip_half(poly, lambda q: q[1] >= zmin - 1e-9, zmin)
    if len(p) < 3:
        return []
    p = _clip_half(p, lambda q: q[1] <= zmax + 1e-9, zmax)
    return p if len(p) >= 3 else []


def revolve_x(sb, y, z, prof, seg, mat):
    "绕 X 轴的闭合截面回转体（prof=[(r, x)] 闭合）"
    loops = []
    for r, x in prof:
        loops.append([(x, y + r * math.cos(2 * math.pi * k / seg), z + r * math.sin(2 * math.pi * k / seg))
                      for k in range(seg)])
    m = len(loops)
    for k in range(m):
        a = loops[k]
        b = loops[(k + 1) % m]
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def rect_ring_x(sb, x0, x1, y0, y1, z0, z1, iy0, iy1, iz0, iz1, mat):
    "矩形环薄板（铭牌凸边框）"
    O = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    I = [(iy0, iz0), (iy1, iz0), (iy1, iz1), (iy0, iz1)]
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        sb.quad((x0, O[a][0], O[a][1]), (x0, O[b][0], O[b][1]), (x1, O[b][0], O[b][1]), (x1, O[a][0], O[a][1]), mat)
        sb.quad((x0, I[a][0], I[a][1]), (x0, I[b][0], I[b][1]), (x1, I[b][0], I[b][1]), (x1, I[a][0], I[a][1]), mat)
    for x in (x0, x1):
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            sb.quad((x, O[a][0], O[a][1]), (x, O[b][0], O[b][1]), (x, I[b][0], I[b][1]), (x, I[a][0], I[a][1]), mat)


# ============================================================ 2. 截面（D012 八边形：竖直 / 上肩斜 / 顶面 / 内面 / 底面 / 下斜）
def sec_x(z):
    "外皮 X(z)"
    if z >= YSH:
        return XO - (z - YSH) * math.tan(TS)
    if z <= YLW:
        return XO - (YLW - z) * math.tan(TL)
    return XO


def sec_n(z):
    "外皮外法向 (nx, nz)"
    if z >= YSH:
        return (math.cos(TS), math.sin(TS))
    if z <= YLW:
        return (math.cos(TL), -math.sin(TL))
    return (1.0, 0.0)


def fillet_geo(zt, zb):
    "肩顶圆角: 圆心、切点"
    xs = sec_x(zt)
    alpha = math.pi * 0.5 + TS
    dt = RR / math.tan(alpha * 0.5)
    ccx = xs - dt
    ccz = zt - RR
    return xs, ccx, ccz


def sec_profile(zt=None, zb=None):
    "外皮闭合截面 (x,z)，逆时针；肩顶带 r=top_round_r 圆角"
    zt = ZT if zt is None else zt
    zb = ZB if zb is None else zb
    xs, ccx, ccz = fillet_geo(zt, zb)
    pts = [(sec_x(zb), zb), (XO, YLW), (XO, YSH)]
    t1 = (ccx + RR * math.cos(TS), ccz + RR * math.sin(TS))
    pts.append(t1)
    for k in (1, 2, 3):
        a = TS + (math.pi * 0.5 - TS) * k / 3.0
        pts.append((ccx + RR * math.cos(a), ccz + RR * math.sin(a)))
    pts += [(XB, zt), (XB, zb)]
    return pts


def offset_xz(pts, d):
    "逆时针凸多边形每边内缩 d（斜接）"
    n = len(pts)
    lines = []
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx = b[0] - a[0]
        dz = b[1] - a[1]
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L
        lines.append(((a[0] + nx * d, a[1] + nz * d), (dx / L, dz / L)))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-12:
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def loft_y(sb, stations, mat, cap_front=True, cap_back=True):
    "沿 Y 放样: stations=[(y, [(x,z)])]，点序一致"
    loops = [[(x, y, z) for x, z in pts] for y, pts in stations]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            sb.quad(a[i], a[j], b[j], b[i], mat)
    if cap_front:
        sb.tri_cap(loops[0], mat, "xz")
    if cap_back:
        sb.tri_cap(loops[-1], mat, "xz")


def ring_prism_y(sb, outer, inner, y0, y1, mat):
    "两同点序闭合环之间的环带，沿 Y 拉伸"
    n = len(outer)
    for y in (y0, y1):
        for i in range(n):
            j = (i + 1) % n
            sb.quad((outer[i][0], y, outer[i][1]), (outer[j][0], y, outer[j][1]),
                    (inner[j][0], y, inner[j][1]), (inner[i][0], y, inner[i][1]), mat)
    for i in range(n):
        j = (i + 1) % n
        sb.quad((outer[i][0], y0, outer[i][1]), (outer[j][0], y0, outer[j][1]),
                (outer[j][0], y1, outer[j][1]), (outer[i][0], y1, outer[i][1]), mat)
        sb.quad((inner[i][0], y0, inner[i][1]), (inner[j][0], y0, inner[j][1]),
                (inner[j][0], y1, inner[j][1]), (inner[i][0], y1, inner[i][1]), mat)

    return


# ============================================================ 3. 构件
def build_frame(col):
    # 功能: 承力内箱, 装甲分缝的缝底; 位置: 主体截面每边内缩 armor_t, 前后各缩 armor_t; 装配: 先立骨架再挂板
    sb = SB()
    prism_y(sb, offset_xz(sec_profile(), T), FRAME_Y0, Y1 - T, GUN)
    ch = sil_cut_rear() + [front_slant_cut()]
    return _finish("MID_frame_01", sb, col, BT["small"], clamp=False, chamfers=ch)


def build_up(col):
    # 功能: 上部竖直装甲带(肩缝↔警示缝), 含检修舱罩开口; 位置: z∈[seam_stripe, shoulder_z], 外侧面 X=x_out 竖直; 装配: 坐内箱, 上下留 30mm 主缝
    sb = SB()
    hy0, hy1 = HY0 - SS, HY1 + SS
    hz = HZ0 - SS
    sec = [(YA, Z_UP0), (Y1, Z_UP0), (Y1, Z_UP1), (hy1, Z_UP1),
           (hy1, hz), (hy0, hz), (hy0, Z_UP1), (YA, Z_UP1)]
    plate_x(sb, sec, XI, XO, ORANGE)
    ch = [c_cut(YREAR, Z_UP1, -1, -1, M["upper_aft_chamfer"])]
    return _finish("MID_armor_up_01", sb, col, BT["tiny"], clamp=False, chamfers=ch)


def build_shoulder(col):
    # 功能: 肩斜面 + 顶面(一整块折弯板，折线不是缝); 位置: shoulder_z 以上至顶面内侧; 装配: 与竖直带在 shoulder_z 留主缝，坐内箱
    sb = SB()
    z0 = YSH + SM * 0.5
    x0 = sec_x(z0)
    xs, ccx, ccz = fillet_geo(ZT, ZB)
    outer = [(x0, z0), (ccx + RR * math.cos(TS), ccz + RR * math.sin(TS))]
    for k in (1, 2, 3):
        a = TS + (math.pi * 0.5 - TS) * k / 3.0
        outer.append((ccx + RR * math.cos(a), ccz + RR * math.sin(a)))
    outer.append((XB, ZT))
    Ri = RR - T
    inner = [(XB, ZT - T), (ccx, ZT - T)]
    for k in (1, 2, 3):
        a = math.pi * 0.5 - (math.pi * 0.5 - TS) * k / 3.0
        inner.append((ccx + Ri * math.cos(a), ccz + Ri * math.sin(a)))
    inner.append((x0 - T / math.cos(TS), z0))
    prism_y(sb, outer + inner, YF + FO_SHO, YREAR, ORANGE)
    z0s = YSH + SM * 0.5
    ch = [c_cut(Y1, ZT, -1, -1, CH_SIL), front_slant_cut()]
    return _finish("MID_armor_shoulder_01", sb, col, BT["small"], clamp=False, chamfers=ch)


def build_mid(col):
    # 功能: 中部竖直装甲带(舷号所在); 位置: 两水平主缝之间, X=x_out 竖直; 装配: 坐内箱
    sb = SB()
    box(sb, XI, XO, YF + FO_MID, YREAR, Z_MID0, Z_MID1, ORANGE)
    ch = [c_cut(YREAR, Z_MID0, -1, 1, M["upper_aft_chamfer"])]
    return _finish("MID_armor_mid_01", sb, col, BT["small"], clamp=False, chamfers=ch)


def build_band(col, idx, y0, y1):
    # 功能: 下部护带(下斜面 + 底面向内包 0.4m); 位置: z<=lower_z, 主缝以下; 装配: 坐内箱, 上沿留 30mm 主缝
    sb = SB()
    z1 = Z_BAND1
    xb = sec_x(ZB)
    xe = xb - 0.40
    off = T / math.cos(TL)
    outer = [(sec_x(z1), z1), (xb, ZB), (xe, ZB)]
    inner = [(xe, ZB + T), (sec_x(ZB + T) - off, ZB + T), (sec_x(z1) - off, z1)]
    if idx == 1:
        # 3f: 主带前边 = 前缘 YF；前下段同一实体前伸到 YFB，前下角 0.10
        zt = spec.z_of_px(632)
        ext_o = [(sec_x(zt), zt), (xb, ZB), (xe, ZB)]
        ext_i = [(xe, ZB + T), (sec_x(ZB + T) - off, ZB + T), (sec_x(zt) - off, zt)]
        prism_y(sb, ext_o + ext_i, YFB, YF + 0.02, ORANGE)
        prism_y(sb, outer + inner, YF, y1, ORANGE)
        jog = M["band_seam_jog"]
        ch = [c_cut(YFB, ZB, 1, 1, 0.10),
              {"co": (0.0, y1 + 0.015 - jog, Z_BAND1), "no": (0.0, 1.0, 1.0)}]
    else:
        prism_y(sb, outer + inner, y0, y1, ORANGE)
        ch = [c_cut(y1, ZB, -1, 1, M["band_aft_chamfer"])]
    return _finish("MID_armor_band_%02d" % idx, sb, col, BT["small"], clamp=False, chamfers=ch)



def _oct(hy_, hz_, c):
    "矩形四角切 45° c 后的八角点(du,v)"
    return [(-hy_ + c, -hz_), (hy_ - c, -hz_), (hy_, -hz_ + c), (hy_, hz_ - c),
            (hy_ - c, hz_), (-hy_ + c, hz_), (-hy_, hz_ - c), (-hy_, -hz_ + c)]


def ring_x(sb, outer, inner, x0, x1, mat):
    "沿 X 挤出的两圈等点数环（outer/inner 均为 (y,z) 点）"
    n = len(outer)
    A = [(x0, a, b) for (a, b) in outer]
    B = [(x1, a, b) for (a, b) in outer]
    C = [(x1, a, b) for (a, b) in inner]
    D = [(x0, a, b) for (a, b) in inner]
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)
        sb.quad(D[j], D[i], C[i], C[j], mat)
        sb.quad(B[i], B[j], C[j], C[i], mat)
        sb.quad(A[j], A[i], D[i], D[j], mat)


def oplate(sb, y, z, poly, dn0, dn1, mat):
    "面内多边形(du,y)沿法向挤出（贴斜面/竖直面通用）"
    x0, z0, nx, nz, ux, uz = _frame(z)

    def P(du, yv, dn):
        return (x0 + du * ux + dn * nx, yv, z0 + du * uz + dn * nz)

    A = [P(a, y + b, dn0) for a, b in poly]
    B = [P(a, y + b, dn1) for a, b in poly]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def oring_uy(sb, y, z, outer, inner, dn0, dn1, mat):
    "面内两圈等点数环（du,y），沿法向挤出"
    x0, z0, nx, nz, ux, uz = _frame(z)

    def P(du, yv, dn):
        return (x0 + du * ux + dn * nx, yv, z0 + du * uz + dn * nz)

    n = len(outer)
    A = [P(a, y + b, dn0) for a, b in outer]
    B = [P(a, y + b, dn1) for a, b in outer]
    C = [P(a, y + b, dn1) for a, b in inner]
    D = [P(a, y + b, dn0) for a, b in inner]
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)
        sb.quad(D[j], D[i], C[i], C[j], mat)
        sb.quad(B[i], B[j], C[j], C[i], mat)
        sb.quad(A[j], A[i], D[i], D[j], mat)


def _chamfer_loop2d(pts, s, min_turn=60.0):
    "2D 闭合多边形凸角切 45°（切边 s）"
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[i - 1]
        b = pts[i]
        c = pts[(i + 1) % n]
        d1 = (b[0] - a[0], b[1] - a[1])
        d2 = (c[0] - b[0], c[1] - b[1])
        L1 = math.hypot(d1[0], d1[1])
        L2 = math.hypot(d2[0], d2[1])
        u1 = (d1[0] / L1, d1[1] / L1)
        u2 = (d2[0] / L2, d2[1] / L2)
        turn = math.degrees(math.atan2(u1[0] * u2[1] - u1[1] * u2[0],
                                      u1[0] * u2[0] + u1[1] * u2[1]))
        if abs(turn) > min_turn and L1 > 3 * s and L2 > 3 * s:
            out.append((b[0] - u1[0] * s, b[1] - u1[1] * s))
            out.append((b[0] + u2[0] * s, b[1] + u2[1] * s))
        else:
            out.append(b)
    return out


def _ray_to_loop(c, p, loop):
    "从 c 过 p 的射线与 loop 的最近交点"
    dx = p[0] - c[0]
    dz = p[1] - c[1]
    best = None
    bt = 1e9
    n = len(loop)
    for i in range(n):
        a = loop[i]
        b = loop[(i + 1) % n]
        ex = b[0] - a[0]
        ez = b[1] - a[1]
        den = -dx * ez + dz * ex
        if abs(den) < 1e-12:
            continue
        ax = a[0] - c[0]
        az = a[1] - c[1]
        t = (ax * (-ez) - az * (-ex)) / den
        u = (dx * az - dz * ax) / den
        if t > 1e-9 and -1e-9 <= u <= 1 + 1e-9 and t < bt:
            bt = t
            best = (c[0] + t * dx, c[1] + t * dz)
    return best


def recess_loops(prof, inset, cut):
    "前端板内凹开口: 内圈切角、外圈同点数"
    inner = _chamfer_loop2d(offset_xz(prof, inset), cut)
    cx = sum(p[0] for p in prof) / len(prof)
    cz = sum(p[1] for p in prof) / len(prof)
    outer = [_ray_to_loop((cx, cz), p, prof) for p in inner]
    return outer, inner


def build_front(col):
    # 功能: 前端面板 = 一整块折弯板（八边形截面外形 + 内凹面板 + 长斜切）；位置: 各侧板前缘之后 0.06；装配: 台阶在侧板前边
    sb = SB()
    prof = sec_profile()
    outl, ins = recess_loops(prof, FRONT_W, C["cover"] * 2.0)
    prism_y(sb, prof, PANEL_Y0 + FRONT_RECESS, PANEL_Y0 + T, ORANGE)
    ring_prism_y(sb, outl, ins, PANEL_Y0, PANEL_Y0 + FRONT_RECESS + 0.0005, ORANGE)
    ch = [front_slant_cut()]
    return _finish("MID_armor_front_01", sb, col, BT["tiny"], clamp=False, chamfers=ch)


def build_raise(col):
    # 功能: 凸起叠板(D014 绿线外形, 贴肩斜面); 位置: 顶边即前上长斜切(内缩 stack1_in), 后缘竖直, 下沿至底边; 装配: 焊斜面, 法向抬高 stack1_h
    sb = SB()
    h = SD["stack1_h"]
    inn = SD["stack1_in"]
    # 顶边 = 主体前上长斜切线沿肩斜面内缩 stack1_in；最高点 <= z_top-0.05
    sdy = SLANT_B[0] - SLANT_A[0]
    sdz = SLANT_B[1] - SLANT_A[1]
    poly_yt = []
    for px, py in M["raise_px"]:
        y = spec.y_of(spec.t_of_px(px))
        z = spec.z_of_px(py)
        if y <= SLANT_B[0]:
            zl = SLANT_A[1] + (y - SLANT_A[0]) * sdz / sdy - inn * math.cos(TS)
        else:
            zl = ZT - 0.05
        z = min(z, zl, ZT - 0.05)
        poly_yt.append((y, (z - YSH) / math.cos(TS)))
    ded = []
    for p in poly_yt:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > 1e-3:
            ded.append(p)
    if len(ded) > 1 and math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < 1e-3:
        ded.pop()
    poly_yt = ded
    nx, nz = math.cos(TS), math.sin(TS)

    def P(y, t, n):
        return (XO - t * math.sin(TS) + n * nx, y, YSH + t * math.cos(TS) + n * nz)

    base = [P(y, t, -0.004) for y, t in poly_yt]
    top = [P(y, t, h) for y, t in offset_convex(poly_yt, inn)]
    sb.face(base[::-1], ORANGE)
    sb.face(top, ORANGE)
    m = len(poly_yt)
    for i in range(m):
        j = (i + 1) % m
        sb.quad(base[i], base[j], top[j], top[i], ORANGE)
    return _finish("MID_raise_01", sb, col, BT["small"], clamp=False, chamfers=[front_slant_cut()])


def build_hatch(col):
    # v10b: v8 门板外观恢复为齐平门；门板随壳面折弯（竖面 + 肩斜段）
    # 外框刻线 = spec hatch_t / hatch_z（x562-597 / y518-558）
    sb = SB()
    HY_D0 = spec.y_of(spec.t_of_px(562.0)); HY_D1 = spec.y_of(spec.t_of_px(597.0))
    ZD0 = spec.front_z(558.0); ZD1 = spec.front_z(518.0)
    ZSH = YSH
    # 竖面门板（盖住 v8 上侧板开口，左侧余量作为门框面）
    box(sb, XO - 0.005, XO + 0.001, 3.345, 6.405, ZD0 + 0.006, ZSH, ORANGE)
    # 肩斜段门板：沿 sec_x(z) 折弯，外凸 1mm，厚 6mm
    sx = lambda z: sec_x(z)
    sec = [(XO + 0.001, ZSH + 0.001), (sx(ZD1) + 0.001, ZD1),
           (sx(ZD1) - 0.005, ZD1), (XO - 0.005, ZSH + 0.001)]
    prism_y(sb, sec, HY_D0 + 0.006, HY_D1 - 0.006, ORANGE)
    # 门板外框刻线（深灰细线，沿门板外缘一圈）
    box(sb, XO + 0.0012, XO + 0.0025, HY_D0 - 0.012, HY_D0, ZD0, ZSH, GUN)
    box(sb, XO + 0.0012, XO + 0.0025, HY_D1, HY_D1 + 0.012, ZD0, ZSH, GUN)
    box(sb, XO + 0.0012, XO + 0.0025, HY_D0 - 0.011, HY_D1 + 0.011, ZD0 - 0.012, ZD0 - 0.001, GUN)
    ss = [(sx(ZSH + 0.001) + 0.002, ZSH + 0.001), (sx(ZD1) + 0.002, ZD1),
          (sx(ZD1) - 0.001, ZD1), (sx(ZSH + 0.001) - 0.001, ZSH + 0.001)]
    prism_y(sb, ss, HY_D0 - 0.012, HY_D0, GUN)
    prism_y(sb, ss, HY_D1, HY_D1 + 0.012, GUN)
    ts = [(sx(ZD1) + 0.002, ZD1), (sx(ZD1 + 0.012) + 0.002, ZD1 + 0.012),
          (sx(ZD1 + 0.012) - 0.001, ZD1 + 0.012), (sx(ZD1) - 0.001, ZD1)]
    prism_y(sb, ts, HY_D0 - 0.011, HY_D1 + 0.011, GUN)
    # 观察窗（门板上部，肩斜面上）：深灰玻璃 + 钢窗框
    wz0, wz1 = 2.71, 3.30
    wy0, wy1 = spec.y_of(spec.t_of_px(563.0)), spec.y_of(spec.t_of_px(595.0))
    ws = [(sx(wz0) + 0.003, wz0), (sx(wz1) + 0.003, wz1),
          (sx(wz1) - 0.001, wz1), (sx(wz0) - 0.001, wz0)]
    prism_y(sb, ws, wy0, wy1, GUN)
    for (za, zb) in ((wz0 - 0.03, wz0), (wz1, wz1 + 0.03)):
        fs = [(sx(za) + 0.005, za), (sx(zb) + 0.005, zb),
              (sx(zb) + 0.012, zb), (sx(za) + 0.012, za)]
        prism_y(sb, fs, wy0 - 0.03, wy1 + 0.03, STEEL)
    for (ya, yb) in ((wy0 - 0.03, wy0), (wy1, wy1 + 0.03)):
        fs = [(sx(wz0 + 0.002) + 0.005, wz0 + 0.002), (sx(wz1 - 0.002) + 0.005, wz1 - 0.002),
              (sx(wz1 - 0.002) + 0.012, wz1 - 0.002), (sx(wz0 + 0.002) + 0.012, wz0 + 0.002)]
        prism_y(sb, fs, ya, yb, STEEL)
    # 窗下小方块 + 两条竖槽（v8 门板小件）
    box(sb, XO + 0.0012, XO + 0.0040, 5.06, 5.22, 1.95, 2.11, GUN)
    box(sb, XO + 0.0012, XO + 0.0034, 4.93, 4.97, 1.80, 2.10, GUN)
    box(sb, XO + 0.0012, XO + 0.0034, 5.69, 5.73, 1.80, 2.10, GUN)
    return _finish("MID_hatch_01", sb, col, 0.0, clamp=False)


def build_hatch_hw(col):
    sb = SB()
    HY_D0 = spec.y_of(spec.t_of_px(562.0))
    for fz in (1.85, 2.45):
        lathe_x(sb, HY_D0 + 0.06, fz, [(0.045, XO + 0.001), (0.045, XO + 0.015),
                                      (0.040, XO + 0.019), (0.033, XO + 0.021)], 24, STEEL)
    for by in (HY_D0 + 0.03, spec.y_of(spec.t_of_px(597.0)) - 0.03):
        for bz in (1.30, 2.58):
            lathe_x(sb, by, bz, [(0.0135, XO + 0.001), (0.0135, XO + 0.011),
                                 (0.0105, XO + 0.014)], 16, STEEL)
    return _finish("MID_hatch_02", sb, col, 0.0, smooth=False)


def c_band_poly(t0, t1):
    P = offset_xz(sec_profile(), T)
    A = offset_xz(P, t0)
    B = offset_xz(P, t1)
    return A + B[::-1]


def build_liner_v10(col):
    sb = SB()
    prism_y(sb, c_band_poly(0.0, 0.05), PANEL_Y0 + T + 0.002, Y1 - T, GUN)
    return _finish("MID_liner_01", sb, col, 0.0, clamp=False, chamfers=[front_slant_cut()])


def build_bay_v10(col):
    # 设备舱：开放内腔（-X 敞开），后壁带检修格/百叶，竖撑在中层
    sb = SB()
    box(sb, 8.201, 8.319, 1.201, 7.349, -1.699, 2.199, GUN)
    box(sb, 7.251, 8.3195, 1.202, 7.348, 2.0805, 2.1985, GUN)
    box(sb, 7.251, 8.3195, 1.202, 7.348, -1.6985, -1.5805, GUN)
    box(sb, 7.251, 8.3195, 1.2015, 1.3195, -1.698, 2.198, GUN)
    box(sb, 7.251, 8.3195, 7.2305, 7.3485, -1.698, 2.198, GUN)
    for (y0, y1) in ((2.30, 3.50), (5.00, 6.20)):
        for (z0, z1) in ((0.78, 1.58), (-1.32, -0.52)):
            box(sb, 8.185, 8.205, y0, y1, z0, z1, GUN)
            box(sb, 8.180, 8.195, y0 - 0.04, y0 - 0.001, z0 - 0.04 + 0.001, z1 + 0.04 - 0.001, STEEL)
            box(sb, 8.180, 8.195, y1 + 0.001, y1 + 0.04, z0 - 0.04 + 0.001, z1 + 0.04 - 0.001, STEEL)
            box(sb, 8.180, 8.195, y0 + 0.001, y1 - 0.001, z1 + 0.001, z1 + 0.04, STEEL)
            box(sb, 8.180, 8.195, y0 + 0.001, y1 - 0.001, z0 - 0.04, z0 - 0.001, STEEL)
            box(sb, 8.130, 8.185, y0 + 0.18, y0 + 0.36, z0 + 0.20, z0 + 0.38, STEEL)
            box(sb, 8.130, 8.185, y1 - 0.34, y1 - 0.16, z1 - 0.36, z1 - 0.18, STEEL)
    for k in range(4):
        z = 0.62 - k * 0.20
        box(sb, 7.90, 8.18, 3.70, 4.80, z - 0.028, z + 0.028, GUN)
    for yc in (1.50, 3.60, 4.90, 6.50):
        box(sb, 7.55, 7.66, yc - 0.05, yc + 0.05, -1.60, 2.10, GUN)
    return _finish("MID_bay_01", sb, col, 0.0)


def build_frame_int_v10(col):
    sb = SB()
    for yr in (1.80, 3.60, 5.40, 7.20):
        prism_y(sb, c_band_poly(0.06, 0.22), yr - 0.06, yr + 0.06, GUN)
        box(sb, 8.30, 8.42, yr - 0.05, yr + 0.05, -0.10, 0.10, GUN)
        prism_y(sb, [(6.95, -2.90), (7.55, -1.70), (7.55, -2.90)], yr - 0.05, yr + 0.05, GUN)
    box(sb, 7.25, 7.40, 1.20, 7.35, 3.42, 3.56, GUN)
    box(sb, 7.00, 7.15, 1.20, 7.35, -2.66, -2.52, GUN)
    box(sb, 6.62, 6.76, PANEL_Y0 + T, 7.20, -3.22, -3.06, GUN)
    return _finish("MID_frame_int_01", sb, col, 0.0)


def build_mount_v10(col):
    sb = SB()
    for yc in (3.20, 6.90):
        cyl_y(sb, 7.45, 2.65, yc - 0.25, yc + 0.25, 0.25, 20, GUN)
        box(sb, 7.30, 7.60, yc - 0.14, yc + 0.14, 2.15, 2.45, GUN)
        box(sb, 7.02, 7.16, yc - 0.06, yc + 0.06, 2.90, 3.80, GUN)
    return _finish("MID_mount_01", sb, col, 0.0)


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


def build_collar(col):
    # 功能: 暗隙连接颈(八边形刚性方管 + 5 道环形加强肋); 位置: 主体与端盖之间; 装配: 插接主体尾框与端盖
    sb = SB()
    tube = offset_xz(sec_profile(), 0.5)
    rib = offset_xz(sec_profile(), 0.5 - 0.05)
    prism_y(sb, tube, Y1, YC0, GUN)
    rib_t = 0.06
    for i in range(5):
        yc = Y1 + (YC0 - Y1) * (i + 1) / 6.0
        ring_prism_y(sb, rib, tube, yc - rib_t * 0.5, yc + rib_t * 0.5, GUN)
    return _finish("MID_collar_01", sb, col, BT["small"], clamp=False, seg=2)


def build_cap(col):
    # v10: 外观照 v8；顶齐平；后上/后下单刀直切（cap_profile_px）
    sb = SB()
    Yta = spec.y_of(spec.t_of_px(656.0)); Ytl = spec.y_of(spec.t_of_px(666.0))
    Ybb = spec.y_of(spec.t_of_px(653.0))
    zt2 = spec.z_of_px(524.0); zb2 = spec.z_of_px(620.0)
    st = []
    for px in (637.0, 645.0, 650.0, 653.0, 656.0, 660.0, 663.0, 666.0):
        y = spec.y_of(spec.t_of_px(px))
        zt = ZT if y <= Yta else ZT + (y - Yta) / (Ytl - Yta) * (zt2 - ZT)
        zb = ZB if y <= Ybb else ZB + (y - Ybb) / (Ytl - Ybb) * (zb2 - ZB)
        st.append((y, sec_profile(zt, zb)))
    loft_y(sb, st, ORANGE, cap_back=False)
    rear = st[-1][1]
    rim = offset_xz(rear, 0.35)
    yr0 = Ytl; yr1 = Ytl - 0.15
    n = len(rim)
    for i in range(n):
        j = (i + 1) % n
        sb.quad((rear[i][0], yr0, rear[i][1]), (rear[j][0], yr0, rear[j][1]),
                (rim[j][0], yr0, rim[j][1]), (rim[i][0], yr0, rim[i][1]), ORANGE)
        sb.quad((rim[i][0], yr0, rim[i][1]), (rim[j][0], yr0, rim[j][1]),
                (rim[j][0], yr1, rim[j][1]), (rim[i][0], yr1, rim[i][1]), GUN)
    sb.face([(x, yr1, z) for x, z in rim], GUN)
    ch = [c_cut(YC0, ZT, 1, -1, CH_SIL), c_cut(YC0, ZB, 1, 1, CH_SIL)]
    return _finish("MID_cap_01", sb, col, BT["medium"], clamp=False, chamfers=ch)


def build_cap_marks(col):
    # 功能: 端盖外侧竖直面前缘竖向警示斜纹(0.22m 宽, 8 段黑白); 位置: 端盖前缘; 装配: 3mm 薄板贴面(薄标识板不挂 bevel)
    sb = SB()
    z0, z1 = YLW + 0.10, YSH - 0.10
    yb0 = YC0 + 0.02
    yb1 = yb0 + 0.22
    seg = (z1 - z0 - 0.22) / 8.0
    for i in range(8):
        za = z0 + 0.22 + i * seg
        poly = [(yb0, za + 0.0003), (yb1, za - 0.22 + 0.0003),
                (yb1, za - 0.22 + seg - 0.0003), (yb0, za + seg - 0.0003)]
        plate_x(sb, poly, XO + 0.0005, XO + 0.0005 + SD["decal_t"], DECAL if i % 2 == 0 else GUN)
    return _finish("MID_cap_02", sb, col, 0.0, smooth=False)

# ---------- 斜面/面内通用件（n=外法向, u=面内切向朝上, v=Y） ----------
def _frame(z):
    nx, nz = sec_n(z)
    return sec_x(z), z, nx, nz, -nz, nx


def obox(sb, y, z, du0, du1, y0, y1, dn0, dn1, mat):
    "面内盒子: u∈[du0,du1], y∈[y0,y1], n∈[dn0,dn1]（相对表面点）"
    x0, z0, nx, nz, ux, uz = _frame(z)
    pts = []
    for du, dn in ((du0, dn0), (du1, dn0), (du1, dn1), (du0, dn1)):
        px = x0 + du * ux + dn * nx
        pz = z0 + du * uz + dn * nz
        pts.append((px, y0, pz))
    pts2 = [(p[0], y1, p[2]) for p in pts]
    sb.face(pts[::-1], mat)
    sb.face(pts2, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(pts[i], pts[j], pts2[j], pts2[i], mat)


def oring(sb, y, z, r0, r1, dn0, dn1, seg, mat):
    "面内圆环: 内外半径 r0..r1, 轴向 dn0..dn1"
    x0, z0, nx, nz, ux, uz = _frame(z)
    loops = []
    for r, dn in ((r0, dn0), (r1, dn0), (r1, dn1), (r0, dn1)):
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            du = r * math.cos(a)
            yv = y + r * math.sin(a)
            ring.append((x0 + du * ux + dn * nx, yv, z0 + du * uz + dn * nz))
        loops.append(ring)
    m = len(loops)
    for k in range(m):
        a = loops[k]
        b = loops[(k + 1) % m]
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def ocyl(sb, y, z, du, r, dn0, dn1, seg, mat):
    "面内小圆柱（角钉），轴沿 n"
    oring_pts = []
    x0, z0, nx, nz, ux, uz = _frame(z)
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        duu = du + r * math.cos(a)
        yv = y + r * math.sin(a)
        A.append((x0 + duu * ux + dn0 * nx, yv, z0 + duu * uz + dn0 * nz))
        B.append((x0 + duu * ux + dn1 * nx, yv, z0 + duu * uz + dn1 * nz))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(seg):
        j = (i + 1) % seg
        sb.quad(A[i], A[j], B[j], B[i], mat)


def hex_plate(sb, y, z, af, dn0, dn1, mat):
    "面内六角薄板（六角孔示意）"
    x0, z0, nx, nz, ux, uz = _frame(z)
    r = af * 0.5 / math.cos(math.radians(30.0))
    A, B = [], []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        du = r * math.cos(a)
        yv = y + r * math.sin(a)
        A.append((x0 + du * ux + dn0 * nx, yv, z0 + du * uz + dn0 * nz))
        B.append((x0 + du * ux + dn1 * nx, yv, z0 + du * uz + dn1 * nz))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(6):
        j = (i + 1) % 6
        sb.quad(A[i], A[j], B[j], B[i], mat)


def hex_n(sb, y, z, af, rise, mat):
    "面上螺栓六角头（沿法向凸起 rise）"
    x0, z0, nx, nz, ux, uz = _frame(z)
    r = af * 0.5 / math.cos(math.radians(30.0))
    A, B = [], []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        du = r * math.cos(a)
        yv = y + r * math.sin(a)
        A.append((x0 + du * ux, yv, z0 + du * uz))
        B.append((x0 + du * ux + rise * nx, yv, z0 + du * uz + rise * nz))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(6):
        j = (i + 1) % 6
        sb.quad(A[i], A[j], B[j], B[i], mat)


# ============================================================ 4. 标识与紧固件
def stripe_pieces():
    "12 个 V 的 YZ 多边形（缝与倒角带处断开），供建模与紧固件避让共用"
    pieces = []
    hb = 0.35
    q = 0.12 * 0.5 * math.sqrt(2.0)
    pitch = (ST1 - ST0) / 12.0
    clear = SM * 0.5 + BT["small"] + 0.002
    for i in range(12):
        if i == 0:
            continue
        yv = ST0 + (i + 0.5) * pitch
        poly = [(yv - hb + q, ZS + hb + q),
                (yv + q, ZS),
                (yv - hb + q, ZS - hb - q),
                (yv - hb - q, ZS - hb + q),
                (yv - q, ZS),
                (yv - hb - q, ZS + hb - q)]
        for pts in (clip_z(poly, ZS + clear, ZS + hb), clip_z(poly, ZS - hb, ZS - clear)):
            if len(pts) >= 3:
                pieces.append(pts)
    return pieces


def build_stripe(col):
    # 功能: 警示 V 形纹(12 个 V, 尖朝 +Y 船尾), 骑在 stripe 主缝上; 位置: 带竖向中心=seam_stripe_z, 带高 0.70; 装配: 3mm 板分贴竖直带, 缝口与倒角带内不放料
    sb = SB()
    for pts in stripe_pieces():
        if min(p[0] for p in pts) < YF + 0.10:
            continue
        plate_x(sb, pts, XO + 0.0005, XO + 0.0005 + SD["decal_t"], DECAL)
    return _finish("MID_stripe_01", sb, col, 0.0, smooth=False)


def build_number(col):
    # 功能: 舷号 08(笔画字, 只有笔画是白色薄板); 位置: num_t x num_z 内居中; 装配: 3mm 薄板贴竖直面
    sb = SB()
    h = NZ1 - NZ0
    w = 0.62 * h
    t = 0.16 * h
    gap = 0.12 * h
    total = 2.0 * w + gap
    g0 = NU0 + (NU1 - NU0 - total) * 0.5
    x0 = XO + 0.0005
    x1 = x0 + SD["decal_t"]
    z0, z1 = NZ0, NZ1
    c = t / math.sqrt(2.0)
    octa = [(g0 + c, z1), (g0 + w - c, z1), (g0 + w, z1 - c), (g0 + w, z0 + c),
            (g0 + w - c, z0), (g0 + c, z0), (g0, z0 + c), (g0, z1 - c)]
    zm = 0.5 * (z0 + z1)
    inner8 = [(g0 + t, z1 - t), (g0 + w * 0.5, z1 - t), (g0 + w - t, z1 - t),
              (g0 + w - t, zm), (g0 + w - t, z0 + t), (g0 + w * 0.5, z0 + t),
              (g0 + t, z0 + t), (g0 + t, zm)]
    faces = []
    for i in range(8):
        j = (i + 1) % 8
        faces.append([octa[i], octa[j], inner8[j], inner8[i]])
    plate_x_faces(sb, x0, x1, faces, [octa, inner8], DECAL)
    ins = 0.0006
    sy0, sz0 = g0 + t + ins, z0 + t + ins
    sy1, sz1 = g0 + w - t - ins, z1 - t - ins
    dyv, dzv = sy1 - sy0, sz1 - sz0
    L = math.hypot(dyv, dzv)
    ny, nz = -dzv / L * (t * 0.35), dyv / L * (t * 0.35)
    plate_x(sb, [(sy0 + ny, sz0 + nz), (sy1 + ny, sz1 + nz),
                 (sy1 - ny, sz1 - nz), (sy0 - ny, sz0 - nz)], x0, x1 + 0.0003, DECAL)
    g8 = g0 + w + gap
    hl = (h + t) / 1.9
    zs = [z0, z0 + t, z0 + hl - t, z0 + hl, z1 - t, z1]
    ys = [g8, g8 + t, g8 + w - t, g8 + w]
    cells = []
    for j in range(5):
        for i in range(3):
            if (j in (1, 3)) and i == 1:
                continue
            cells.append([(ys[i], zs[j]), (ys[i + 1], zs[j]), (ys[i + 1], zs[j + 1]), (ys[i], zs[j + 1])])
    outer = [(g8, z0), (g8 + t, z0), (g8 + w - t, z0), (g8 + w, z0),
             (g8 + w, z0 + t), (g8 + w, z0 + hl - t), (g8 + w, z0 + hl), (g8 + w, z1 - t),
             (g8 + w, z1), (g8 + w - t, z1), (g8 + t, z1), (g8, z1),
             (g8, z1 - t), (g8, z0 + hl), (g8, z0 + hl - t), (g8, z0 + t)]
    hole_lo = [(g8 + t, z0 + t), (g8 + w - t, z0 + t), (g8 + w - t, z0 + hl - t), (g8 + t, z0 + hl - t)]
    hole_up = [(g8 + t, z0 + hl), (g8 + w - t, z0 + hl), (g8 + w - t, z1 - t), (g8 + t, z1 - t)]
    plate_x_faces(sb, x0, x1, cells, [outer, hole_lo, hole_up], DECAL)
    return _finish("MID_number_01", sb, col, 0.0, smooth=False)


LOCK_PTS = [(428, 543), (427, 600), (553, 522), (553, 530), (612, 548)]
LABEL_PTS = [(430, 597), (460, 585), (430, 623), (653, 607)]


def build_lockpt(col):
    # 功能: 面板快拆锁点 x5(圆形沉台+中心六角孔+外圈凸环); 位置: 参考图小凸点(新 z 换算, 斜面点沿法向); 装配: 凸环座焊在板面/斜面
    sb = SB()
    for px, py in LOCK_PTS:
        y = spec.y_of(spec.t_of_px(px))
        z = spec.z_of_px(py)
        if HY0 - 0.09 < y < HY1 + 0.09 and z > HZ0 - 0.09:
            y = HY0 - 0.016 - 0.06 - 0.02
        on_slope = (z >= YSH) or (z <= YLW)
        if on_slope:
            oring(sb, y, z, 0.044, 0.056, 0.0, 0.0085, 32, STEEL)
            hex_plate(sb, y, z, 0.022, 0.0005, 0.0025, GUN)
        else:
            prof = [(0.044, XO - 0.0005), (0.056, XO - 0.0005), (0.056, XO + 0.0045),
                    (0.0545, XO + 0.0085), (0.0455, XO + 0.0085), (0.044, XO + 0.0045)]
            revolve_x(sb, y, z, prof, 32, STEEL)
            hex_x(sb, y, z, 0.022, XO + 0.0005, XO + 0.0025, GUN)
    # 叠板下沿骑边锁点（D014 raise_lock_px）
    yl = spec.y_of(spec.t_of_px(M["raise_lock_px"][0]))
    zl = spec.z_of_px(M["raise_lock_px"][1])
    oring(sb, yl, zl, 0.044, 0.056, 0.060, 0.0685, 32, STEEL)
    hex_plate(sb, yl, zl, 0.022, 0.0605, 0.0625, GUN)
    return _finish("MID_lockpt_01", sb, col, 0.0, smooth=False)


def build_label(col):
    # 功能: 维护铭牌 x4(深色薄板+凸边框+两颗角钉); 位置: 参考图深色块(最后一块在端盖, 斜面上的沿法向); 装配: 板贴面, 边框压边, 角钉固定
    sb = SB()
    hy, hz = 0.21, 0.11
    ch = []
    dz = {(430, 597): 0.04}
    for px, py in LABEL_PTS:
        y = spec.y_of(spec.t_of_px(px))
        z = spec.z_of_px(py) + dz.get((px, py), 0.0)
        if z <= YLW:
            # 下斜面铭牌：八角板 + 八角边框环 + 角钉（small 切角）
            oplate(sb, y, z, _oct(hy, hz, CH_SMALL), 0.0005, 0.0035, GUN)
            oring_uy(sb, y, z, _oct(hy + 0.0005, hz + 0.0005, CH_SMALL),
                  _oct(hy - 0.015, hz - 0.015, CH_SMALL * 0.55), 0.0030, 0.0075, STEEL)
            for sy, sz in ((-1, -1), (1, 1)):
                ocyl(sb, y + sy * (hy - 0.0075), z + 0.0, sz * (hz - 0.0075), 0.006, 0.0075, 0.0105, 16, STEEL)
        else:
            plate_x(sb, [(y + a, z + b) for a, b in _oct(hy, hz, CH_SMALL)],
                    XO + 0.0005, XO + 0.0035, GUN)
            ring_x(sb, [(y + a, z + b) for a, b in _oct(hy + 0.0005, hz + 0.0005, CH_SMALL)],
                   [(y + a, z + b) for a, b in _oct(hy - 0.015, hz - 0.015, CH_SMALL * 0.55)],
                   XO + 0.0030, XO + 0.0075, STEEL)
            for sy, sz in ((-1, -1), (1, 1)):
                lathe_x(sb, y + sy * (hy - 0.0075), z + sz * (hz - 0.0075),
                        [(0.006, XO + 0.0075), (0.006, XO + 0.0105)], 16, STEEL)
    return _finish("MID_label_01", sb, col, 0.0, smooth=False, chamfers=ch)


def build_fasteners(col):
    # 功能: 主缝两侧紧固件(M16 六角头, 凸 12mm); 位置: 各主缝两侧各排 0.10m(斜面沿法向), V 纹与舱罩开口处让位; 装配: 拧进结构内箱
    sb = SB()
    head = SD["bolt_M16_head"]
    rise = 0.012
    pitch = SD["bolt_pitch"]
    br = head * 0.5 / math.cos(math.radians(30.0)) + 0.003
    pieces = [(min(p[0] for p in pts), max(p[0] for p in pts),
               min(p[1] for p in pts), max(p[1] for p in pts)) for pts in stripe_pieces()]

    def bolt_free(y, z):
        for y0, y1, z0, z1 in pieces:
            if y + br > y0 and y - br < y1 and z + br > z0 and z - br < z1:
                return False
        if HY0 - SS - br < y < HY1 + SS + br and HZ0 - SS - br < z:
            return False
        return True

    def row(y0, y1, z):
        n = int(math.floor((y1 - y0) / pitch)) + 1
        for k in range(n):
            y = y0 + k * pitch
            if y > y1 + 1e-9:
                break
            if bolt_free(y, z):
                hex_n(sb, y, z, head, rise, STEEL)

    ya, yb = YA + 0.15, Y1 - 0.15
    row(ya, yb, ZS - 0.10)
    row(ya, yb, ZS + 0.10)
    row(ya, yb, YSH - 0.10)
    row(ya, yb, YSH + 0.10 * math.cos(TS))
    row(ya, yb, YLW + 0.10)
    row(ya, yb, YLW - 0.10 * math.cos(TL))
    z0, z1 = ZB + 0.55, YLW - 0.30
    for y in (YB - 0.10, YB + 0.10):
        n = int(math.floor((z1 - z0) / pitch)) + 1
        for k in range(n):
            z = z0 + k * pitch
            if z > z1 + 1e-9:
                break
            if bolt_free(y, z):
                hex_n(sb, y, z, head, rise, STEEL)
    return _finish("MID_fastener_01", sb, col, 0.004)


def build_lift(col):
    # 功能: 吊装环 x2(座板+圆环); 位置: 顶面(x 靠内侧面), 重心两侧对称, 间距=模块长 50%; 装配: 座板焊顶面, 环穿座耳
    sb = SB()
    cy = 0.5 * (Y0 + Y1)
    span = 0.5 * (Y1 - Y0)
    bx = XB + 0.5
    for sgn in (-1.0, 1.0):
        y = cy + sgn * span * 0.5
        box(sb, bx - 0.08, bx + 0.08, y - 0.11, y + 0.11, ZT - 0.004, ZT + 0.026, STEEL)
        R = SD["ring_d"] * 0.5 + 0.024
        r = 0.024
        cz = ZT + 0.026 + R
        to_w = (lambda ox: (lambda a, b, c: Vector((ox[0] + c, ox[1] + a, ox[2] + b))))((bx, y, cz))
        for P, tg in parts.torus(to_w, R, r, 32, 12, "ring"):
            sb.face([tuple(p) for p in P], STEEL)
    return _finish("MID_lift_01", sb, col, BT["tiny"], clamp=False)


# ============================================================ 5. 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_liner_v10(col))
    made.append(build_bay_v10(col))
    made.append(build_frame_int_v10(col))
    made.append(build_mount_v10(col))
    made.append(build_up(col))
    made.append(build_shoulder(col))
    made.append(build_mid(col))
    made.append(build_band(col, 1, YA, YB - SM * 0.5))
    made.append(build_band(col, 2, YB + SM * 0.5, YREAR))
    made.append(build_front(col))
    made.append(build_raise(col))
    made.append(build_hatch(col))
    made.append(build_hatch_hw(col))
    made.append(build_stripe(col))
    made.append(build_number(col))
    made.append(build_lockpt(col))
    made.append(build_label(col))
    made.append(build_collar(col))
    made.append(build_cap(col))
    made.append(build_cap_marks(col))
    made.append(build_fasteners(col))
    return [o.name for o in made]