# -*- coding: utf-8 -*-
"""v13f 校验。blender -b --factory-startup --python tools/checks_mid08_v13f.py"""
import bpy, bmesh, importlib.util, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
import spec
M = spec.MID08
SD = spec.STANDARD
RES = {}
y_px = lambda px: spec.y_of(spec.t_of_px(px))
z_px = lambda py: spec.z_of_px(py)

# ---- v13e 快照模块（比对 path_of）----
sp0 = importlib.util.spec_from_file_location("m13e", os.path.join(ROOT, "modules/versions/mid08_v13e.py"))
m0 = importlib.util.module_from_spec(sp0)
sp0.loader.exec_module(m0)
OLD_CALLS = [
    (["slope_up", "face"], m0.HATCH_Z[0] - m0.DOOR_GAP, m0.HATCH_Z[1] + m0.DOOR_GAP),
    (["slope_up"], m0.WIN_Z[0], m0.WIN_Z[1]),
    (["slope_up"], spec.z_of_px(534.0), spec.z_of_px(503.0)),
    (["slope_up", "face", "slope_lo"], None, m0.ZBAND - m0.SM * 0.5),
    (["lip_up_end", "lip_up", "slope_up"], m0.ZS + m0.SM * 0.5, None),
    (["slope_lo", "lip_lo", "lip_lo_end"], None, m0.ZBAND - m0.SM * 0.5),
]
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m08", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp)
sys.modules["m08"] = m
sp.loader.exec_module(m)
RES["3_path_diff"] = []
for (fac, a, b) in OLD_CALLS:
    pa = m0.SEC.path_of(fac, a, b)
    pb = m.SEC.path_of(fac, a, b)
    d = 0.0
    if len(pa) != len(pb):
        d = 9.9
    else:
        for q1, q2 in zip(pa, pb):
            d = max(d, math.hypot(q1[0] - q2[0], q1[1] - q2[1]))
    RES["3_path_diff"].append({"facets": fac[0], "n": len(pb), "diff": round(d, 9)})

col = bpy.data.collections.new("C")
bpy.context.scene.collection.children.link(col)
names = m.build({"collection": col})
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
def bvh(nm):
    ob = bpy.data.objects.get(nm)
    return BVHTree.FromObject(ob, deps) if ob else None

# ---------- 1. 颈部件在船内 ----------
NECK = [n for n in names if n.startswith("MID_collar_01") or n.startswith("MID_neck_")]
outer_closed = m.SEC.outer + [m.SEC.outer[0]]
def in_sec(x, z):
    ins = False
    n = len(outer_closed)
    for i in range(n):
        a = outer_closed[i]; b = outer_closed[(i + 1) % n]
        if (a[1] > z) != (b[1] > z):
            xx = a[0] + (z - a[1]) * (b[0] - a[0]) / ((b[1] - a[1]) or 1e-9)
            if x < xx: ins = not ins
    return ins
bad = 0
tot = 0
for nm in NECK:
    ob = bpy.data.objects[nm]
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        tot += 1
        if p.x > 8.80 - 0.05 or p.y < 7.4721 - 1e-6 or p.y > m.Y_CAP0 + 1e-6 or p.z < m.ZB - 1e-6 or p.z > m.ZT + 1e-6 or not in_sec(p.x, p.z):
            bad += 1
RES["1_neck_inside"] = {"parts": len(NECK), "verts": tot, "outside": bad}

# ---------- 2. 横块 / 竖柱 z 范围 ----------
zchk = []
for (bid, y0px, y1px, d0, mat, _n) in spec.MID08_NECK_BLOCKS:
    ob = bpy.data.objects.get("MID_neck_blk_" + bid)
    if ob is None:
        zchk.append((bid, "MISSING"))
        continue
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    xmax = max(v.x for v in vs)
    out = [v for v in vs if v.x > xmax - 0.001]
    zchk.append((bid, round(min(v.z for v in out) - spec.z_of_px(y1px), 4), round(max(v.z for v in out) - spec.z_of_px(y0px), 4)))
res2 = [(bid, a, b) for (bid, a, b) in [(q[0], q[1] if isinstance(q[1], str) else q[1], q[2] if len(q) > 2 else None) for q in [(q[0],) + tuple(q[1:]) for q in zchk]]]
RES["2_block_z_err"] = zchk

# ---------- 5. 审计 ----------
nm_e = dg_e = 0
mats = set()
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    for x in ob.data.materials:
        if x:
            mats.add(x.name)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    nm_e += len([e for e in bm.edges if len(e.link_faces) != 2])
    dg_e += len([f for f in bm.faces if f.calc_area() < 1e-6])
    bm.free()
RES["5_audit"] = {"nonmanifold": nm_e, "degenerate": dg_e, "materials": sorted(mats), "mat_count": len(mats)}
pen = {}
TN = [bvh(n) for n in NECK if bvh(n) is not None]
RES["5_neck_pair_overlaps"] = sum(len(TN[i].overlap(TN[j])) for i in range(len(TN)) for j in range(i + 1, len(TN)))

# ---------- 6. 回归 ----------
reg = {}
ob = bpy.data.objects["MID_number_01"]
bm = bmesh.new(); bm.from_mesh(ob.data)
reg["08_nonmanifold"] = len([e for e in bm.edges if len(e.link_faces) != 2])
bm.free()
drift = 0
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    if kind == "ring_decal":
        for (yy, zz, w2, h2) in m.resolve(px, size):
            mm, ff = m.detail_frame(yy, zz)
            if (mm.translation - m.place_on(m.SEC.facet_at(zz), yy, zz, 0.0).translation).length > 0.0005:
                drift += 1
reg["ring_drift"] = drift
badt = 0
TREES = [t for t in [bvh(n2) for n2 in ("MID_armor_up_01", "MID_armor_mid_01", "MID_armor_shoulder_01",
                                        "MID_armor_band_01", "MID_armor_band_02", "MID_raise_01",
                                        "MID_hatch_01", "MID_cap_01")] if t]
for b in m.BOLT_PTS:
    m4 = m.place_on(m.facet_of(b["z"]), b["y"], b["z"], m.WELD)
    o = m4.translation.copy(); nv = m4.col[2].to_3d().normalized()
    best = None
    for t2 in TREES:
        hit, nor, idx, dist = t2.ray_cast(o + nv * 0.30, -nv, 1.0)
        if hit is not None and (best is None or dist < best[0]):
            best = (dist, hit)
    if best is None or (best[1] - o).length > 0.003:
        badt += 1
reg["bolts_kept"] = len(m.BOLT_PTS)
reg["bolts_bad"] = badt
reg["bolts_removed"] = len(m.BOLTS)
reg["hatch_04"] = "MID_hatch_04" in names
reg["hatch_05"] = "MID_hatch_05" in names
bmc = bmesh.new(); bmc.from_mesh(bpy.data.objects["MID_cap_01"].data)
reg["cap_nonplanar"] = len([f for f in bmc.faces if max((v.co - f.calc_center_median()).dot(f.normal) for v in f.verts) > 0.002])
bmc.free()
RES["6_regress"] = reg

# ---------- 4. 像素差 ----------
def load_rgb(path):
    img = bpy.data.images.load(path)
    ww, hh = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(hh, ww, 4)[::-1, :, :3]
    s = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)
    bpy.data.images.remove(img)
    return np.clip(s, 0, 1) * 255.0

PXM = 1280 / 16.05
def w2p(y, z):
    return (640 + (y - 2.978) * PXM, 360 - (z - 0.428) * PXM)
A = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13f.png"))
B = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13e.png"))
diff = np.abs(A - B).mean(axis=2)
mask = np.ones(diff.shape, dtype=bool)
x0, yy0 = w2p(7.35, 4.00)
x1, yy1 = w2p(m.Y_CAP0, -3.10)
mask[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))] = False
RES["4_side_diff"] = {"outside_neck_mean": round(float(diff[mask].mean()), 3),
                      "neck_mean": round(float(diff[~mask].mean()), 3),
                      "exempt_pct": round(100.0 * (1 - mask.sum() / mask.size), 2)}
tri = m.BAND_TRI[0]
cy = sum(p[0] for p in tri) / 3.0
cz = sum(p[1] for p in tri) / 3.0
cxp, cyp = w2p(cy, cz)
RES["6_regress"]["tri_brightness"] = round(float(A[int(cyp) - 2:int(cyp) + 3, int(cxp) - 2:int(cxp) + 3].mean()), 1)
print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False, default=str))
