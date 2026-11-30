# -*- coding: utf-8 -*-
"""v13d 校验。blender -b --factory-startup --python tools/checks_mid08_v13d.py"""
import bpy, bmesh, importlib.util, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
import spec
from tools.asset_paths import resolve_asset
M = spec.MID08
SD = spec.STANDARD
RES = {}
y_px = lambda px: spec.y_of(spec.t_of_px(px))
z_px = lambda py: spec.z_of_px(py)

# ---- v13c 端盖轮廓快照 ----
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13c.blend"))
old_cap = bpy.data.objects["MID_cap_01"]
OLD = [old_cap.matrix_world @ v.co for v in old_cap.data.vertices]


def env(vs, px):
    y = y_px(px)
    zs = [v.z for v in vs if abs(v.y - y) < 0.03]
    return (min(zs), max(zs)) if zs else None


# ---- 建 v13d ----
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m08", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp)
sys.modules["m08"] = m
sp.loader.exec_module(m)
col = bpy.data.collections.new("C")
bpy.context.scene.collection.children.link(col)
names = m.build({"collection": col})
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()


def bvh(nm):
    ob = bpy.data.objects.get(nm)
    return BVHTree.FromObject(ob, deps) if ob else None


def bm_of(nm):
    bm = bmesh.new()
    bm.from_mesh(bpy.data.objects[nm].data)
    return bm


# ---------- 2 端盖轮廓 + 非平面 ----------
new_cap = bpy.data.objects["MID_cap_01"]
NEW = [new_cap.matrix_world @ v.co for v in new_cap.data.vertices]
errs = []
for px in range(637, 667):
    a = env(OLD, px)
    b = env(NEW, px)
    if a and b:
        errs.append(max(abs(a[0] - b[0]), abs(a[1] - b[1])))
bm = bm_of("MID_cap_01")
npf = len([f for f in bm.faces if max((v.co - f.calc_center_median()).dot(f.normal) for v in f.verts) > 0.002])
bm.free()
RES["2_cap"] = {"profile_max_m": round(max(errs), 4) if errs else None, "nonplanar": npf}

# ---------- 3 连接颈 ----------
bm = bm_of("MID_collar_01")
npf = len([f for f in bm.faces if max((v.co - f.calc_center_median()).dot(f.normal) for v in f.verts) > 0.002])
bad_edge = 0
for f in bm.faces:
    ls = [e.calc_length() for e in f.edges]
    if ls and min(ls) > 1e-9 and min(ls) / max(ls) < 0.02:
        bad_edge += 1
bm.free()
col_v = [bpy.data.objects["MID_collar_01"].matrix_world @ v.co for v in bpy.data.objects["MID_collar_01"].data.vertices]
ys = sorted(set(round(v.y, 4) for v in col_v))
rows = {}
for v in col_v:
    rows.setdefault(round(v.y, 4), []).append(v)
cnts = set(len(r) for r in rows.values())
RES["3_neck"] = {"nonplanar": npf, "thin_faces": bad_edge, "y_min": round(min(v.y for v in col_v), 4),
                 "y_max": round(max(v.y for v in col_v), 4),
                 "stations": len(rows), "station_vert_counts": sorted(cnts)[:3],
                 "in_frame_silhouette": all(M["z_bot"] < v.z < M["z_top"] for v in col_v)}
ts = BVHTree.FromObject(bpy.data.objects["MID_endframe_rear_01"], deps)
ov = {"MID_collar_01": 0, "MID_collar_fl_1": 0, "MID_collar_fl_2": 0}
for nmx in ov:
    a = BVHTree.FromObject(bpy.data.objects[nmx], deps)
    ov[nmx] = len(a.overlap(ts))
gap = min(abs(v.y - 7.4721) for nmx in ("MID_collar_fl_1",) for v in
          [bpy.data.objects[nmx].matrix_world @ x.co for x in bpy.data.objects[nmx].data.vertices])
RES["3_neck"]["overlap_with_endframe"] = ov
RES["3_neck"]["rear_flange_gap_mm"] = round(gap * 1000, 2)
cf = [bpy.data.objects["MID_collar_fl_2"].matrix_world @ x.co for x in bpy.data.objects["MID_collar_fl_2"].data.vertices]
RES["3_neck"]["front_flange_to_cap_mm"] = round((max(v.y for v in cf) - M["x_out"] * 0 - spec.y_of(spec.t_of_px(637.0))) * 1000, 2)

# ---------- 4 frame_int ----------
fi = [bpy.data.objects["MID_frame_int_01"].matrix_world @ v.co for v in bpy.data.objects["MID_frame_int_01"].data.vertices]
inter = 0
b1 = BVHTree.FromObject(bpy.data.objects["MID_frame_int_01"], deps)
for nmx in ("MID_endframe_rear_01", "MID_armor_band_02"):
    b2 = BVHTree.FromObject(bpy.data.objects[nmx], deps)
    inter += len(b1.overlap(b2))
RES["4_frame_int"] = {"y_max": round(max(v.y for v in fi), 4), "inter_with_endframe_band": inter}

# ---------- 5 D9 ----------
d9 = [bpy.data.objects["MID_det_D9"].matrix_world @ v.co for v in bpy.data.objects["MID_det_D9"].data.vertices]
lin = BVHTree.FromObject(bpy.data.objects["MID_liner_01"], deps)
floor = min(lin.find_nearest(v)[3] for v in d9)
it = len(BVHTree.FromObject(bpy.data.objects["MID_det_D9"], deps).overlap(lin))
it2 = len(BVHTree.FromObject(bpy.data.objects["MID_det_D9"], deps).overlap(b1))
RES["5_d9"] = {"floor_gap_mm": round(floor * 1000, 2), "inter_liner": it, "inter_frame_int": it2}

# ---------- 6 父子接触 ----------
TAB = {"MID_bay_01": ["MID_frame_int_01", "MID_liner_01"], "MID_bay_02": ["MID_frame_int_01", "MID_liner_01"],
       "MID_mount_01": ["MID_frame_int_01", "MID_bay_01"], "MID_lamp_01": ["MID_collar_01"],
       "MID_link_01": ["MID_frame_int_01", "MID_bay_01", "MID_mount_01"]}
tab = []
for child, pars in TAB.items():
    cb = bpy.data.objects.get(child)
    if cb is None:
        continue
    best = 9.9
    for p in pars:
        po = bpy.data.objects.get(p)
        if po is None:
            continue
        t = BVHTree.FromObject(po, deps)
        for v in cb.data.vertices:
            best = min(best, t.find_nearest(cb.matrix_world @ v.co)[3])
    tab.append((child, round(best * 1000, 2)))
RES["6_contact_mm"] = tab

# ---------- 7 叠板轮廓 ----------
rv = [bpy.data.objects["MID_raise_01"].matrix_world @ v.co for v in bpy.data.objects["MID_raise_01"].data.vertices]


def seg(p, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ez * ez
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / L2))
    return math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ez * t))


rp = [(y_px(a), z_px(b)) for a, b in M["raise_px"]]
d2 = []
for p in rp:
    best = 9.9
    n = len(rv)
    for i in range(n):
        best = min(best, seg(p, (rv[i].y, rv[i].z), (rv[(i + 1) % n].y, rv[(i + 1) % n].z)))
    d2.append(round(best, 4))
RES["7_raise"] = {"max_m": max(d2), "per_point": d2}

# ---------- 8 审计 ----------
nm_e = dg_e = 0
mats = set()
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    for x in ob.data.materials:
        if x:
            mats.add(x.name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    nm_e += len([e for e in bm.edges if len(e.link_faces) != 2])
    dg_e += len([f for f in bm.faces if f.calc_area() < 1e-6])
    bm.free()
RES["8_audit"] = {"nonmanifold": nm_e, "degenerate": dg_e, "materials": len(mats)}

# ---------- 9 v13c 3-7 不退步 ----------
rings = []
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    if kind == "ring_decal":
        for (y, z, w, h) in m.resolve(px, size):
            rings.append((did, y, z))
RES["9_rings"] = len(rings)
others = [(b["y"], b["z"]) for b in m.BOLT_PTS]
RES["9_bolt_nearest"] = round(min((math.hypot(y - o[0], z - o[1]) for (_, y, z) in rings for o in others), default=9.9), 3)
bad = 0
TREES = [bt for bt in [bvh(n2) for n2 in ("MID_armor_up_01", "MID_armor_mid_01", "MID_armor_shoulder_01",
                                         "MID_armor_band_01", "MID_armor_band_02", "MID_raise_01",
                                         "MID_hatch_01", "MID_cap_01")] if bt]
for b in m.BOLT_PTS:
    m4 = m.place_on(m.facet_of(b["z"]), b["y"], b["z"], m.WELD)
    o = m4.translation.copy()
    nv = m4.col[2].to_3d().normalized()
    best = None
    for t in TREES:
        hit, nor, idx, dist = t.ray_cast(o + nv * 0.30, -nv, 1.0)
        if hit is not None and (best is None or dist < best[0]):
            best = (dist, hit)
    if best is None or (best[1] - o).length > 0.003:
        bad += 1
RES["9_bolts"] = {"kept": len(m.BOLT_PTS), "bad": bad, "removed": len(m.BOLTS)}
cnt = {}
for r in m.BOLTS:
    cnt[r["why"]] = cnt.get(r["why"], 0) + 1
RES["9_removed"] = cnt
# 三角亮度 + side 像素差
def load_rgb(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    s = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)
    bpy.data.images.remove(img)
    return np.clip(s, 0, 1) * 255.0


PXM = 1280 / 16.05
def w2p(y, z):
    return (640 + (y - 2.978) * PXM, 360 - (z - 0.428) * PXM)

A = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13d.png"))
B = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13c.png"))
diff = np.abs(A - B).mean(axis=2)
mask = np.ones(diff.shape, dtype=bool)
# 颈区
x0, yy0 = w2p(7.35, 4.00)
x1, yy1 = w2p(8.6018, -3.10)
mask[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))] = False
# 端盖两切角区
for (ya, yb, za, zb) in ((y_px(656), y_px(666), 3.0, 4.3), (y_px(653), y_px(666), -3.4, -2.0)):
    x0, yy0 = w2p(ya, za); x1, yy1 = w2p(yb, zb)
    mask[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))] = False
# D9 框
x0, yy0 = w2p(y_px(420) - 0.1, z_px(620) + 0.1); x1, yy1 = w2p(y_px(464) + 0.1, z_px(640) - 0.1)
mask[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))] = False
RES["1_side_diff"] = {"masked_mean": round(float(diff[mask].mean()), 3),
                      "cap_region_mean": None, "exempt_pct": round(100.0 * (1 - mask.sum() / mask.size), 2)}
x0, yy0 = w2p(spec.y_of(spec.t_of_px(637.0)), M["z_top"]); x1, yy1 = w2p(10.3, M["z_bot"])
sub = diff[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))]
RES["1_side_diff"]["cap_region_mean"] = round(float(sub.mean()), 3)
tri = m.BAND_TRI[0]
cy = sum(p[0] for p in tri) / 3.0
cz = sum(p[1] for p in tri) / 3.0
cxp, cyp = w2p(cy, cz)
patch = A[int(cyp) - 2:int(cyp) + 3, int(cxp) - 2:int(cxp) + 3]
RES["9_tri_brightness"] = round(float(patch.mean()), 1)

print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False))
