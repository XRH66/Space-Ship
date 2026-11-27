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

# ============================================================ 0. 数值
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
YB = spec.y_of(M["seam_band_t"])
YRA = spec.y_of(M["raise_t1"]); ZRA = M["raise_zbot"]
HY0 = spec.y_of(M["hatch_t"][0]); HY1 = spec.y_of(M["hatch_t"][1])
HZ0, HZ1 = M["hatch_z"]
ST0 = spec.y_of(M["stripe_t"][0]); ST1 = spec.y_of(M["stripe_t"][1])
NU0 = spec.y_of(M["num_t"][0]); NU1 = spec.y_of(M["num_t"][1])
NZ0, NZ1 = M["num_z"]
RR = M["top_round_r"]
YA = Y0 + T + SM
Z_WALL = ZT - RR
Z_TOPW = ZS + SM * 0.5
Z_MID1 = ZS - SM * 0.5
Z_MID0 = ZBD + SM * 0.5
Z_BAND1 = ZBD - SM * 0.5
CAP_R = 0.35

MATS = ["M_Armor_Orange", "M_Gunmetal_Frame", "M_Steel_Exposed", "M_Decal_Stripe"]
ORANGE, GUN, STEEL, DECAL = 0, 1, 2, 3
MAT_DEF = {
    "M_Armor_Orange":   ((0.665, 0.238, 0.046), 0.15, 0.45),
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


def _finish(name, sb, col, bevel=0.0, smooth=True):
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
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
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


def hull_x(z):
    "顶板外表面 X(z)：Z_WALL 以下竖直，以上 r=top_round_r 圆弧"
    if z <= Z_WALL:
        return XO
    s = (z - Z_WALL) / RR
    return (XO - RR) + RR * math.sqrt(max(0.0, 1.0 - s * s))


def hull_n(z):
    if z <= Z_WALL:
        return (1.0, 0.0)
    s = (z - Z_WALL) / RR
    return (math.sqrt(max(0.0, 1.0 - s * s)), s)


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


# ============================================================ 2. 构件
def build_frame(col):
    # 功能: 承力内箱, 装甲分缝的缝底; 位置: 主体每边内缩 armor_t, 外侧面后退 armor_t, 顶面跟顶板内弧; 装配: 先立骨架再挂板
    sb = SB()
    prof = [(XB, ZT - T), (XO - RR, ZT - T)]
    r2 = RR - T
    for k in range(1, 9):
        a = math.radians(90.0 - 90.0 * k / 8.0)
        prof.append((XO - RR + r2 * math.cos(a), Z_WALL + r2 * math.sin(a)))
    prof += [(XI, Z_WALL), (XI, ZB + T), (XB, ZB + T)]
    prism_y(sb, prof, Y0 + T, Y1 - T, GUN)
    return _finish("MID_frame_01", sb, col, BT["small"])


def build_top(col):
    # 功能: 顶部主装甲(含顶面, 顶外棱 r=top_round_r 圆角, 检修口); 位置: Z>=警示缝, 全顶面; 装配: 坐在结构内箱上
    sb = SB()
    ya, yb = YA, Y1
    z0, zw = Z_TOPW, Z_WALL
    ys = [ya, HY0, HY1, yb]
    zs = [z0, HZ0, HZ1, zw]
    for x, flip in ((XO, False), (XI, True)):
        for i in range(3):
            for j in range(3):
                if i == 1 and j == 1:
                    continue
                q = [(x, ys[i], zs[j]), (x, ys[i + 1], zs[j]),
                     (x, ys[i + 1], zs[j + 1]), (x, ys[i], zs[j + 1])]
                sb.face(q[::-1] if flip else q, ORANGE)
    for j in range(3):
        for y in (ya, yb):
            sb.face([(XI, y, zs[j]), (XO, y, zs[j]), (XO, y, zs[j + 1]), (XI, y, zs[j + 1])], ORANGE)
    for i in range(3):
        sb.face([(XI, ys[i], z0), (XO, ys[i], z0), (XO, ys[i + 1], z0), (XI, ys[i + 1], z0)], ORANGE)
    for y in (HY0, HY1):
        sb.face([(XI, y, HZ0), (XO, y, HZ0), (XO, y, HZ1), (XI, y, HZ1)], ORANGE)
    for z in (HZ0, HZ1):
        sb.face([(XI, HY0, z), (XO, HY0, z), (XO, HY1, z), (XI, HY1, z)], ORANGE)
    # 顶部包裹段: L 形截面沿 Y 拉伸, 与竖壁顶共用环线（Y 向按检修口分点）
    cs = [(XI, zw), (XO, zw)]
    NARC = 8
    for k in range(1, NARC + 1):
        a = math.radians(90.0 * k / NARC)
        cs.append((XO - RR + RR * math.cos(a), zw + RR * math.sin(a)))
    cs.append((XB, ZT))
    cs.append((XB, ZT - T))
    cs.append((XO - RR, ZT - T))
    for k in range(NARC - 1, 0, -1):
        a = math.radians(90.0 * k / NARC)
        cs.append((XO - RR + (RR - T) * math.cos(a), zw + (RR - T) * math.sin(a)))
    m = len(cs)
    for k in range(len(ys) - 1):
        y0s, y1s = ys[k], ys[k + 1]
        for i in range(1, m):
            j = (i + 1) % m
            sb.quad((cs[i][0], y0s, cs[i][1]), (cs[j][0], y0s, cs[j][1]),
                    (cs[j][0], y1s, cs[j][1]), (cs[i][0], y1s, cs[i][1]), ORANGE)
    for y, flip in ((ya, True), (yb, False)):
        pts = [(x, y, z) for x, z in (cs if not flip else cs[::-1])]
        sb.tri_cap(pts, ORANGE, "xz")
    return _finish("MID_armor_top_01", sb, col, BT["medium"])


def build_mid(col):
    # 功能: 中部主装甲带(编号板所在); 位置: 两水平主缝之间; 装配: 坐在结构内箱上, 上下留 30mm 缝
    sb = SB()
    box(sb, XI, XO, YA, Y1, Z_MID0, Z_MID1, ORANGE)
    return _finish("MID_armor_mid_01", sb, col, BT["medium"])


def build_band(col, idx, y0, y1):
    # 功能: 下部护带(底部向内包 0.4m 折边); 位置: 主缝以下, 在 seam_band_t 处竖缝分两块; 装配: 折边压在底框上
    sb = SB()
    prof = [(XO - 0.4, ZB), (XO, ZB), (XO, Z_BAND1), (XI, Z_BAND1), (XI, ZB + T), (XO - 0.4, ZB + T)]
    prism_y(sb, prof, y0, y1, ORANGE)
    return _finish("MID_armor_band_%02d" % idx, sb, col, BT["medium"])


def build_front(col):
    # 功能: 前端面板(朝 -Y, 前外竖棱切角); 位置: 模块前端; 装配: 与侧板留 30mm 主缝, 坐在结构内箱端面
    sb = SB()
    poly = [(XB, Y0), (XO - T, Y0), (XO, Y0 + T), (XB, Y0 + T)]
    prism_z(sb, poly, ZB, ZT, ORANGE)
    return _finish("MID_armor_front_01", sb, col, BT["medium"])


def build_raise(col):
    # 功能: 凸起叠板(梯形断面, 后上角 45° 切角); 位置: t0+0.3m..raise_t1, 顶板面上; 装配: 贴顶板外皮, 四边斜坡收头
    y0 = Y0 + 0.3
    y1 = YRA
    z0, z1 = ZRA, ZT - 0.35
    cut = 0.15 * (z1 - z0)
    poly = [(y0, z0), (y1, z0), (y1, z1 - cut), (y1 - cut, z1), (y0, z1)]
    top = offset_convex(poly, SD["stack1_in"])
    h = SD["stack1_h"]
    sb = SB()
    base = []
    for y, z in poly:
        nx, nz = hull_n(z)
        base.append((hull_x(z) - nx * 0.004, y, z - nz * 0.004))
    out = []
    for y, z in top:
        nx, nz = hull_n(z)
        out.append((hull_x(z) + nx * h, y, z + nz * h))
    n = len(poly)
    for i in range(1, n - 1):
        sb.face([base[0], base[i], base[i + 1]], ORANGE)
        sb.face([out[0], out[i], out[i + 1]], ORANGE)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(base[i], base[j], out[j], out[i], ORANGE)
    return _finish("MID_raise_01", sb, col, BT["medium"])


def build_hatch(col):
    # 功能: 内凹检修盖(观察窗+双快拆锁+四角螺栓); 位置: 顶板 hatch_t x hatch_z, 盖板下沉 hatch_sink; 装配: 盖板背面靠结构内箱, 四周 seam_sub 缝
    sb = SB()
    cy0, cy1 = HY0 + SS, HY1 - SS
    cz0, cz1 = HZ0 + SS, HZ1 - SS
    xf = XO - SD["hatch_sink"]
    xb = xf - SD["armor_t_min"]
    cw, ch = cy1 - cy0, cz1 - cz0
    ww, wh = cw * 0.70, ch * 0.25
    wy0 = cy0 + (cw - ww) * 0.5
    wy1 = wy0 + ww
    wz1 = cz1 - ch * 0.10
    wz0 = wz1 - wh
    pocket_plate_x(sb, xb, xf, cy0, cy1, cz0, cz1, wy0, wy1, wz0, wz1, 0.030, ORANGE, GUN)
    return _finish("MID_hatch_01", sb, col, BT["tiny"])


def build_hatch_hw(col):
    # 功能: 检修盖五金(双快拆锁 + 四角 M16 螺栓); 位置: 盖板上左缘与四角; 装配: 锁座穿盖板压紧, 螺栓拧进盖板衬套
    sb = SB()
    cy0, cy1 = HY0 + SS, HY1 - SS
    cz0, cz1 = HZ0 + SS, HZ1 - SS
    xf = XO - SD["hatch_sink"]
    ch = cz1 - cz0
    # 快拆锁: 左侧(朝向 -Y)上下各一, 锥顶圆台凸 20mm
    for fz in (0.30, 0.70):
        z = cz0 + ch * fz
        lathe_x(sb, cy0 + 0.085, z, [(0.045, xf - 0.001), (0.045, xf + 0.013),
                                     (0.040, xf + 0.017), (0.033, xf + 0.019)], 24, STEEL)
    # 四角 M16 螺栓（圆头锥台; 微型件不挂倒角）
    for by in (cy0 + 0.12, cy1 - 0.12):
        for bz in (cz0 + 0.12, cz1 - 0.12):
            lathe_x(sb, by, bz, [(0.0135, xf - 0.001), (0.0135, xf + 0.009),
                                 (0.0105, xf + 0.012)], 16, STEEL)
    return _finish("MID_hatch_02", sb, col, 0.0, smooth=False)


def build_stripe(col):
    # 功能: 警示 V 形纹(11 个 V, 尖朝 -Y); 位置: 主缝上方, 下沿离缝 0.06m, 带高 0.32m; 装配: 贴外侧面 +0.5mm 薄板
    sb = SB()
    zt = ZS + 0.06 + 0.32
    zb = ZS + 0.06
    zc = 0.5 * (zt + zb)
    run = 0.16
    w = 0.09
    d = w * math.sqrt(2.0)
    pitch = (ST1 - ST0) / 11.0
    for i in range(11):
        yt = ST0 + i * pitch + (pitch - (run + d)) * 0.5
        poly = [(yt + run, zt), (yt, zc), (yt + run, zb), (yt + run + d, zb), (yt + d, zc), (yt + run + d, zt)]
        plate_x(sb, poly, XO + 0.0005, XO + 0.0005 + SD["decal_t"], DECAL)
    return _finish("MID_stripe_01", sb, col, 0.0, smooth=False)


def build_number(col):
    # 功能: 舷号 08(方角字体, 0 带斜杠); 位置: num_t x num_z; 装配: 贴外侧面 +0.5mm 薄板
    sb = SB()
    h = NZ1 - NZ0
    w = 0.979
    t = 0.18 * h
    gap = 0.36
    eps = 0.0004
    x0 = XO + 0.0005
    x1 = x0 + SD["decal_t"]

    def rect(yy0, yy1, zz0, zz1):
        plate_x(sb, [(yy0 + eps, zz0 + eps), (yy1 - eps, zz0 + eps),
                     (yy1 - eps, zz1 - eps), (yy0 + eps, zz1 - eps)], x0, x1, DECAL)

    def ring_digit(gy):
        rect(gy, gy + w, NZ1 - t, NZ1)
        rect(gy, gy + w, NZ0, NZ0 + t)
        rect(gy, gy + t, NZ0 + t, NZ1 - t)
        rect(gy + w - t, gy + w, NZ0 + t, NZ1 - t)

    gy0 = NU0 + 0.22
    ring_digit(gy0)
    # 0 的斜杠：只贯穿字腔（不搭接环条，避免共面重叠）
    sx0, sz0 = gy0 + t + 0.002, NZ0 + t + 0.002
    sx1, sz1 = gy0 + w - t - 0.002, NZ1 - t - 0.002
    dyv, dzv = sx1 - sx0, sz1 - sz0
    L = math.hypot(dyv, dzv)
    ny, nz = -dzv / L * 0.08, dyv / L * 0.08
    plate_x(sb, [(sx0 + ny, sz0 + nz), (sx1 + ny, sz1 + nz),
                 (sx1 - ny, sz1 - nz), (sx0 - ny, sz0 - nz)], x0, x1 + 0.0003, DECAL)
    # 8: 上下横 + 中横 + 左右竖分四段
    gy = gy0 + w + gap
    zc = 0.5 * (NZ0 + NZ1)
    rect(gy, gy + w, NZ1 - t, NZ1)
    rect(gy, gy + w, NZ0, NZ0 + t)
    rect(gy, gy + w, zc - t * 0.5, zc + t * 0.5)
    rect(gy, gy + t, NZ0 + t, zc - t * 0.5)
    rect(gy, gy + t, zc + t * 0.5, NZ1 - t)
    rect(gy + w - t, gy + w, NZ0 + t, zc - t * 0.5)
    rect(gy + w - t, gy + w, zc + t * 0.5, NZ1 - t)
    return _finish("MID_number_01", sb, col, 0.0, smooth=False)


def ring_y(sb, ox0, ox1, oz0, oz1, ix0, ix1, iz0, iz1, y0, y1, mat):
    "XZ 平面方环沿 Y 拉伸（加强肋）"
    O = [(ox0, oz0), (ox1, oz0), (ox1, oz1), (ox0, oz1)]
    I = [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)]
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        sb.quad((O[a][0], y0, O[a][1]), (O[b][0], y0, O[b][1]), (O[b][0], y1, O[b][1]), (O[a][0], y1, O[a][1]), mat)
        sb.quad((I[a][0], y0, I[a][1]), (I[b][0], y0, I[b][1]), (I[b][0], y1, I[b][1]), (I[a][0], y1, I[a][1]), mat)
    for y in (y0, y1):
        sb.quad((ox0, y, oz0), (ox1, y, oz0), (ix1, y, iz0), (ix0, y, iz0), mat)
        sb.quad((ox0, y, oz1), (ox1, y, oz1), (ix1, y, iz1), (ix0, y, iz1), mat)
        sb.quad((ox0, y, oz0), (ox0, y, oz1), (ix0, y, iz1), (ix0, y, iz0), mat)
        sb.quad((ox1, y, oz0), (ox1, y, oz1), (ix1, y, iz1), (ix1, y, iz0), mat)


def build_collar(col):
    # 功能: 暗隙里的连接颈(方管+5 道环形加强肋); 位置: 主体与端盖之间 1.1m 暗隙; 装配: 插接主体尾框与端盖
    sb = SB()
    cx0, cx1 = XB + 0.5, XO - 0.5
    cz0, cz1 = ZB + 0.5, ZT - 0.5
    box(sb, cx0, cx1, Y1, YC0, cz0, cz1, GUN)
    rib_t = 0.06
    for i in range(5):
        yc = Y1 + (YC0 - Y1) * (i + 1) / 6.0
        ring_y(sb, cx0 - 0.05, cx1 + 0.05, cz0 - 0.05, cz1 + 0.05,
               cx0 + 0.002, cx1 - 0.002, cz0 + 0.002, cz1 - 0.002,
               yc - rib_t * 0.5, yc + rib_t * 0.5, GUN)
    return _finish("MID_collar_01", sb, col, BT["small"])


def build_cap(col):
    # 功能: 端盖(圆角方箱壳+内部深灰); 位置: cap_t0..cap_t1; 装配: 套在连接颈上, 外面与主体齐平
    sb = SB()
    z0, z1 = ZB + 0.3, ZT - 0.3
    loop = rounded_rect_xy(XB, XO, YC0, YC1, CAP_R, 6)
    xL, xR = XB + CAP_R, XO - CAP_R
    xO0, xO1 = xL + 0.15, xR - 0.15
    i0 = None
    for i, p in enumerate(loop):
        if abs(p[1] - YC1) < 1e-9 and abs(p[0] - xR) < 1e-9:
            i0 = i
    if i0 is None:
        raise RuntimeError("cap: 未找到后棱切点")
    loop2 = []
    for k, p in enumerate(loop):
        loop2.append(p)
        if k == i0:
            loop2.append((xO1, YC1))
            loop2.append((xO0, YC1))
    m = len(loop2)
    zi = [z0, z0 + 0.15, z1 - 0.15, z1]
    xi = [xL, xO0, xO1, xR]
    # 后立面: 后边条带 + 矩形凹腔（内部深灰）
    for i in range(3):
        for j in range(3):
            if i == 1 and j == 1:
                continue
            sb.face([(xi[i], YC1, zi[j]), (xi[i + 1], YC1, zi[j]),
                     (xi[i + 1], YC1, zi[j + 1]), (xi[i], YC1, zi[j + 1])], ORANGE)
    yf = YC1 - 0.15
    sb.face([(xO0, YC1, z0 + 0.15), (xO1, YC1, z0 + 0.15), (xO1, yf, z0 + 0.15), (xO0, yf, z0 + 0.15)], GUN)
    sb.face([(xO0, YC1, z1 - 0.15), (xO1, YC1, z1 - 0.15), (xO1, yf, z1 - 0.15), (xO0, yf, z1 - 0.15)], GUN)
    sb.face([(xO0, YC1, z0 + 0.15), (xO0, YC1, z1 - 0.15), (xO0, yf, z1 - 0.15), (xO0, yf, z0 + 0.15)], GUN)
    sb.face([(xO1, YC1, z0 + 0.15), (xO1, YC1, z1 - 0.15), (xO1, yf, z1 - 0.15), (xO1, yf, z0 + 0.15)], GUN)
    sb.face([(xO0, yf, z0 + 0.15), (xO1, yf, z0 + 0.15), (xO1, yf, z1 - 0.15), (xO0, yf, z1 - 0.15)], GUN)
    # 侧壁: 环线沿 Z 分 3 段, 跳过后面 3 段（由后框代面）
    skip = set()
    for k in range(m):
        p = loop2[k]; q = loop2[(k + 1) % m]
        if abs(p[1] - YC1) < 1e-9 and abs(q[1] - YC1) < 1e-9:
            skip.add(k)
    for k in range(m):
        if k in skip:
            continue
        p = loop2[k]; q = loop2[(k + 1) % m]
        for j in range(3):
            sb.quad((p[0], p[1], zi[j]), (q[0], q[1], zi[j]),
                    (q[0], q[1], zi[j + 1]), (p[0], p[1], zi[j + 1]), ORANGE)
    # 顶/底盖（凸多边形扇形）
    cx = 0.5 * (XB + XO); cy = 0.5 * (YC0 + YC1)
    for z, flip in ((z1, False), (z0, True)):
        c = (cx, cy, z)
        for k in range(m):
            p = loop2[k]; q = loop2[(k + 1) % m]
            tri = [c, (p[0], p[1], z), (q[0], q[1], z)]
            sb.face(tri[::-1] if flip else tri, ORANGE)
    return _finish("MID_cap_01", sb, col, BT["medium"])


def build_cap_marks(col):
    # 功能: 端盖外侧面(朝 +X)前缘竖向警示斜纹(0.22m 宽, 8 段黑白); 位置: 端盖前缘; 装配: 3mm 薄板贴面（薄标识板不挂 bevel）
    sb = SB()
    z0, z1 = ZB + 0.3, ZT - 0.3
    yb0 = YC0 + CAP_R + 0.02
    yb1 = yb0 + 0.22
    zs0 = z0 + 0.1 + 0.22
    seg = (z1 - z0 - 0.2 - 0.22) / 8.0
    for i in range(8):
        za = zs0 + i * seg
        poly = [(yb0, za + 0.0003), (yb1, za - 0.22 + 0.0003),
                (yb1, za - 0.22 + seg - 0.0003), (yb0, za + seg - 0.0003)]
        plate_x(sb, poly, XO + 0.0005, XO + 0.0005 + SD["decal_t"], DECAL if i % 2 == 0 else GUN)
    return _finish("MID_cap_02", sb, col, 0.0, smooth=False)


def build_fasteners(col):
    # 功能: 主缝两侧紧固件(M16 六角头, 凸 12mm); 位置: 距缝 0.10m, 间距 bolt_pitch, 只在缝两侧; 装配: 穿过装甲拧进结构内箱
    sb = SB()
    head = SD["bolt_M16_head"]
    rise = 0.012
    pitch = SD["bolt_pitch"]

    def row(y0, y1, z):
        n = int(math.floor((y1 - y0) / pitch)) + 1
        for k in range(n):
            y = y0 + k * pitch
            if y > y1 + 1e-9:
                break
            hex_x(sb, y, z, head, XO, XO + rise, STEEL)

    yA = YA + 0.15
    yB = Y1 - 0.15
    row(yA, yB, ZS - 0.10)
    yskip0 = ST0 - 0.06
    yskip1 = ST1 + 0.06
    n = int(math.floor((yB - yA) / pitch)) + 1
    for k in range(n):
        y = yA + k * pitch
        if y > yB + 1e-9:
            break
        if yskip0 - pitch * 0.5 < y < yskip1 + pitch * 0.5:
            continue
        hex_x(sb, y, ZS + 0.10, head, XO, XO + rise, STEEL)
    row(yA, yB, ZBD - 0.10)
    row(yA, yB, ZBD + 0.10)
    z0, z1 = ZB + 0.2, Z_BAND1 - 0.15
    for x in (YB - 0.10, YB + 0.10):
        n = int(math.floor((z1 - z0) / pitch)) + 1
        for k in range(n):
            z = z0 + k * pitch
            if z > z1 + 1e-9:
                break
            hex_x(sb, x, z, head, XO, XO + rise, STEEL)
    return _finish("MID_fastener_01", sb, col, 0.004)


def build_lift(col):
    # 功能: 吊装环 x2(座板+圆环); 位置: 顶面, 重心两侧对称, 间距=模块长 50%; 装配: 座板焊在顶板, 环穿座耳
    sb = SB()
    cy = 0.5 * (Y0 + Y1)
    span = 0.5 * (Y1 - Y0)
    bx = 8.0
    for sgn in (-1.0, 1.0):
        y = cy + sgn * span * 0.5
        box(sb, bx - 0.08, bx + 0.08, y - 0.11, y + 0.11, ZT - 0.004, ZT + 0.026, STEEL)
        R = SD["ring_d"] * 0.5 + 0.024
        r = 0.024
        cz = ZT + 0.026 + R
        to_w = (lambda ox: (lambda a, b, c: Vector((ox[0] + c, ox[1] + a, ox[2] + b))))((bx, y, cz))
        polys = parts.torus(to_w, R, r, 32, 12, "ring")
        for P, tg in polys:
            sb.face([tuple(p) for p in P], STEEL)
    return _finish("MID_lift_01", sb, col, BT["tiny"])


# ============================================================ 3. 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_frame(col))
    made.append(build_top(col))
    made.append(build_mid(col))
    made.append(build_band(col, 1, YA, YB - SM * 0.5))
    made.append(build_band(col, 2, YB + SM * 0.5, Y1))
    made.append(build_front(col))
    made.append(build_raise(col))
    made.append(build_hatch(col))
    made.append(build_hatch_hw(col))
    made.append(build_stripe(col))
    made.append(build_number(col))
    made.append(build_collar(col))
    made.append(build_cap(col))
    made.append(build_cap_marks(col))
    made.append(build_fasteners(col))
    made.append(build_lift(col))
    return [o.name for o in made]