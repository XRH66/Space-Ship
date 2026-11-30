# -*- coding: utf-8 -*-
"""B1 全船总成级白模（blockout）。

只建 +X 侧，每个对象加 Mirror(X) 修改器（不应用）。
所有数值来自 gate/assemblies.json 的 layout（由 tools/measure_assemblies.py 实测生成）。
体块用两视剪影放样：hulls = 侧视 Z 剖面 + 俯视半宽的超椭圆截面；
pods = 侧视 Z 剖面 + 俯视 X 区间的超椭圆放样；plates/vees = 折面放样；ducts = 方涵道框。
"""
import bpy
import bmesh
import json
import math
import os

from modules.ship_kit import find_principled

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE = os.path.join(ROOT, "gate", "assemblies.json")
with open(GATE, encoding="utf-8") as f:
    GIS = json.load(f)
LAYOUT = GIS["layout"]
L = 46.0


def y_of_t(t):
    return -L / 2.0 + t * L


# ---------------------------------------------------------------- 基础
def _se(a, b, n, th):
    """超椭圆参数点（同 bodies.superellipse 的指数式，保留符号）。"""
    c, s = math.cos(th), math.sin(th)
    e = 2.0 / n
    return (a * math.copysign(abs(c) ** e, c), b * math.copysign(abs(s) ** e, s))


def half_ring(t, zb, zt, xh, n, m):
    """X>=0 半超椭圆环（t 处横切），returns [(x,y,z)]。"""
    cz, b = 0.5 * (zb + zt), 0.5 * (zt - zb)
    y = y_of_t(t)
    out = []
    for i in range(m + 1):
        th = -math.pi / 2.0 + math.pi * i / m
        x, z = _se(xh, b, n, th)
        out.append((max(x, 0.0), y, cz + z))
    return out


def full_ring(t, zb, zt, x_in, x_out, n, m):
    cz, b = 0.5 * (zb + zt), 0.5 * (zt - zb)
    cx, a = 0.5 * (x_in + x_out), 0.5 * (x_out - x_in)
    y = y_of_t(t)
    out = []
    for i in range(m):
        th = 2.0 * math.pi * i / m
        x, z = _se(a, b, n, th)
        out.append((cx + x, y, cz + z))
    return out


def _obj(name, polys, mat, coll):
    verts = []
    index = {}
    faces = []
    for poly in polys:
        idx = []
        for p in poly:
            k = (round(float(p[0]), 5), round(float(p[1]), 5), round(float(p[2]), 5))
            i = index.get(k)
            if i is None:
                i = len(verts)
                index[k] = i
                verts.append(k)
            idx.append(i)
        # 去重相邻重复点
        clean = []
        for i in idx:
            if not clean or clean[-1] != i:
                clean.append(i)
        if len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if len(clean) >= 3:
            faces.append(clean)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.data.materials.append(mat)
    mod = ob.modifiers.new("Mirror", "MIRROR")
    mod.use_axis = (True, False, False)
    mod.use_clip = True
    mod.merge_threshold = 0.002
    return ob


def _loft(rings, closed_ring=True, cap_first=True, cap_last=True):
    polys = []
    for A, B in zip(rings, rings[1:]):
        n = len(A)
        pairs = [(i, (i + 1) % n) for i in range(n)] if closed_ring else [(i, i + 1) for i in range(n - 1)]
        for i, j in pairs:
            polys.append([A[i], A[j], B[j], B[i]])
    if cap_first:
        polys.append(list(rings[0]))
    if cap_last:
        polys.append(list(reversed(rings[-1])))
    return polys


def _plate(poly, x0, x1, c):
    """(Y,Z) 多边形沿 X 拉伸，两端倒角。poly 需闭合顺序。"""
    ys = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cy, cz = sum(ys) / len(ys), sum(zs) / len(zs)
    def shrunk(k):
        out = []
        for y, z in poly:
            dy, dz = y - cy, z - cz
            d = math.hypot(dy, dz)
            f = max(0.0, 1.0 - k / d) if d > 1e-9 else 1.0
            out.append((cy + dy * f, cz + dz * f))
        return out
    a = [(x0, y, z) for y, z in poly]
    b = [(x0 + c, y, z) for y, z in shrunk(c)]
    cc = [(x1 - c, y, z) for y, z in shrunk(c)]
    d = [(x1, y, z) for y, z in poly]
    # 贴对称面的端不封口（交给 Mirror 焊接），否则内部重合面 -> 非流形
    return _loft([a, b, cc, d], True, x0 > 1e-6, True)


def _beam(x0, x1, y0, y1, z0, z1, c=0.04):
    c = min(c, abs(x1 - x0) * 0.3, abs(y1 - y0) * 0.3, abs(z1 - z0) * 0.3)
    return _plate([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, c)


def _duct(t0, t1, x0, x1, z0, z1, wall):
    y0, y1 = y_of_t(t0), y_of_t(t1)
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    inn = [(x0 + wall, z0 + wall), (x1 - wall, z0 + wall), (x1 - wall, z1 - wall), (x0 + wall, z1 - wall)]
    Of = [(x, y0, z) for x, z in o]
    Ob = [(x, y1, z) for x, z in o]
    If = [(x, y0, z) for x, z in inn]
    Ib = [(x, y1, z) for x, z in inn]
    polys = []
    for i in range(4):
        j = (i + 1) % 4
        polys.append([Of[i], Of[j], If[j], If[i]])      # 前环面
        polys.append([Ib[i], Ib[j], Ob[j], Ob[i]])      # 后环面
        polys.append([Of[i], Ob[i], Ob[j], Of[j]])      # 外壁
        polys.append([If[j], Ib[j], Ib[i], If[i]])      # 内壁
    return polys


def _ring_annulus(y0, z0, r_out, r_in, h, segs):
    """Z 轴环形半环（X>=0），θ∈[0,π] 扫过 +X 半周。"""
    secs = []
    for i in range(segs + 1):
        th = math.pi * i / segs
        st, ct = math.sin(th), math.cos(th)
        cy = y0 + 0.0
        sec = []
        for r, zz in ((r_out, z0), (r_out, z0 + h), (r_in, z0 + h), (r_in, z0)):
            sec.append((r * st, y0 + r * ct, zz))
        secs.append(sec)
    return _loft(secs, True, False, False)


def _half_cyl(y0, z0, r, h, segs):
    top, bot = [], []
    for i in range(segs + 1):
        th = math.pi * i / segs
        x, y = r * math.sin(th), y0 + r * math.cos(th)
        top.append((x, y, z0 + h))
        bot.append((x, y, z0))
    polys = [list(top), list(reversed(bot))]
    for i in range(segs):
        polys.append([bot[i], bot[i + 1], top[i + 1], top[i]])
    return polys


# ---------------------------------------------------------------- build
def make_mat():
    m = bpy.data.materials.get("M_Clay")
    if m is None:
        m = bpy.data.materials.new("M_Clay")
    m.use_nodes = True
    b = find_principled(m.node_tree)
    if b:
        b.inputs["Base Color"].default_value = (0.58, 0.58, 0.60, 1.0)
        b.inputs["Metallic"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.62
    m.diffuse_color = (0.58, 0.58, 0.60, 1.0)
    return m


def build(ctx):
    coll = ctx["collection"]
    mat = make_mat()
    objs = []

    for h in LAYOUT["hulls"]:
        rings = [half_ring(t, zb, zt, xh, h["n"], h["m"]) for t, zb, zt, xh in h["stations"]]
        objs.append(_obj(h["obj"], _loft(rings, closed_ring=False), mat, coll))

    for p in LAYOUT["pods"]:
        rings = [full_ring(t, zb, zt, xi, xo, p["n"], p["m"]) for t, zb, zt, xi, xo in p["stations"]]
        objs.append(_obj(p["obj"], _loft(rings), mat, coll))

    for p in LAYOUT["plates"]:
        objs.append(_obj(p["obj"], _plate(p["poly"], p["x0"], p["x1"], p["c"]), mat, coll))

    for v in LAYOUT["vees"]:
        rings = []
        for t, zb, zt, xi, xo, kink in v["stations"]:
            y = y_of_t(t)
            zm = 0.5 * (zb + zt) + kink
            # 截面 = 竖板（外缘 xo 是直棱，正视才顶得住 19.5m 全宽；kink 只微调外缘中线）
            rings.append([(xi, y, zt), (xo, y, zt - 0.020), (xo, y, zb + 0.020), (xi, y, zb)])
        objs.append(_obj(v["obj"], _loft(rings), mat, coll))

    for b in LAYOUT["boxes"]:
        polys = []
        for x0, x1, y0, y1, z0, z1 in b["beams"]:
            polys.extend(_beam(x0, x1, y0, y1, z0, z1))
        objs.append(_obj(b["obj"], polys, mat, coll))

    for d in LAYOUT["ducts"]:
        objs.append(_obj(d["obj"], _duct(d["t0"], d["t1"], d["x0"], d["x1"], d["z0"], d["z1"], d["wall"]), mat, coll))

    for r in LAYOUT["rings"]:
        if "r_out" in r:
            polys = _ring_annulus(r["y"], r["z"], r["r_out"], r["r_in"], r["h"], r["segs"])
        else:
            polys = _half_cyl(r["y"], r["z"], r["r"], r["h"], r["segs"])
        objs.append(_obj(r["obj"], polys, mat, coll))

    print("B1_BLOCKOUT objects=%d" % len(objs))
    return [o.name for o in objs]
