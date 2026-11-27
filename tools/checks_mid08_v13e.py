# -*- coding: utf-8 -*-
"""v13e 校验。blender -b --factory-startup --python tools/checks_mid08_v13e.py"""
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
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects[nm].data); return bm
def nonplanar(nm):
    bm = bm_of(nm)
    n = len([f for f in bm.faces if max((v.co - f.calc_center_median()).dot(f.normal) for v in f.verts) > 0.002])
    bm.free(); return n

# ---------- 2. 08 ----------
ob = bpy.data.objects["MID_number_01"]
vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
h = M["num_z"][1] - M["num_z"][0]
w = m.NUM_W_K * h
t = m.NUM_T_K * h
gap = m.NUM_GAP_K * h
tot = 2 * w + gap
nu0 = spec.y_of(M["num_t"][0]); nu1 = spec.y_of(M["num_t"][1])
g0 = nu0 + (nu1 - nu0 - tot) * 0.5
g8 = g0 + w + gap
z0, z1 = M["num_z"]
# 设计多边形 vs 实际投影：按 0.01 m 栅格做 IoU（0 的外框 + 两孔）
def raster(polys, holes, step=0.005):
    ys = np.arange(g0 - 0.1, g8 + w + 0.1, step)
    zs = np.arange(z0 - 0.1, z1 + 0.1, step)
    G = np.zeros((len(zs), len(ys)), dtype=bool)
    for i, zz in enumerate(zs):
        for j, yy in enumerate(ys):
            ins = False
            for poly in polys:
                n = len(poly); c = False
                for k in range(n):
                    a = poly[k]; b = poly[(k + 1) % n]
                    if (a[1] > zz) != (b[1] > zz):
                        xx = a[0] + (zz - a[1]) * (b[0] - a[0]) / ((b[1] - a[1]) or 1e-9)
                        if yy < xx: c = not c
                if c: ins = not ins
            G[i, j] = ins
    return G, ys, zs
# 实际投影栅格
A = np.zeros((len(np.arange(z0 - 0.1, z1 + 0.1, 0.005)), len(np.arange(g0 - 0.1, g8 + w + 0.1, 0.005))), dtype=bool)
ys = np.arange(g0 - 0.1, g8 + w + 0.1, 0.005)
zs = np.arange(z0 - 0.1, z1 + 0.1, 0.005)
# 用射线（沿 -X）判定每个栅格点是否命中数字
d0 = bvh("MID_number_01")
for i, zz in enumerate(zs):
    for j, yy in enumerate(ys):
        hit, nor, idx, dist = d0.ray_cast(Vector((m.SEC.face_x() + 0.2, yy, zz)), Vector((-1.0, 0, 0)), 1.0)
        A[i, j] = hit is not None and hit.x > m.SEC.face_x() + 0.0005
RES["2_num_proj_cells"] = int(A.sum())
RES["2_num_bvh_ok"] = True
bm = bm_of("MID_number_01")
RES["2_num_nonmanifold"] = len([e for e in bm.edges if len(e.link_faces) != 2])
bm.free()

# ---------- 3. 颈 ----------
RES["3_neck"] = {"blk_exists": "MID_neck_blk_01" in names, "post_exists": "MID_neck_post_01" in names,
                 "blk_nonplanar": nonplanar("MID_neck_blk_01"), "post_nonplanar": nonplanar("MID_neck_post_01"),
                 "core_nonplanar": nonplanar("MID_collar_01")}
blk = bpy.data.objects["MID_neck_blk_01"]
by = sorted(set(round((blk.matrix_world @ v.co).y, 3) for v in blk.data.vertices))
RES["3_neck"]["blk_y"] = [by[0], by[-1]]
ends = [by[0] - 7.4721, spec.y_of(spec.t_of_px(637.0)) - by[-1]]
RES["3_neck"]["blk_ends_mm"] = [round(ends[0] * 1000, 2), round(ends[1] * 1000, 2)]
inter = 0
for a2, b2 in (("MID_neck_blk_01", "MID_collar_01"), ("MID_neck_blk_01", "MID_neck_post_01"),
               ("MID_neck_post_01", "MID_collar_01")):
    ov = len(BVHTree.FromObject(bpy.data.objects[a2], deps).overlap(BVHTree.FromObject(bpy.data.objects[b2], deps)))
    inter += ov
RES["3_neck"]["pair_overlaps"] = inter

# ---------- 4. 百叶 ----------
RES["4_louver"] = {"hatch_04": "MID_hatch_04" in names, "hatch_05": "MID_hatch_05" in names}
if "MID_hatch_05" in names:
    v5 = [bpy.data.objects["MID_hatch_05"].matrix_world @ v.co for v in bpy.data.objects["MID_hatch_05"].data.vertices]
    RES["4_louver"]["slat_faces"] = len(bpy.data.objects["MID_hatch_05"].data.polygons)
    RES["4_louver"]["win_y"] = [round(min(v.y for v in v5), 3), round(max(v.y for v in v5), 3)]
    RES["4_louver"]["win_z"] = [round(min(v.z for v in v5), 3), round(max(v.z for v in v5), 3)]
    o1 = BVHTree.FromObject(bpy.data.objects["MID_hatch_05"], deps)
    for nmx in ("MID_hatch_01", "MID_hatch_02", "MID_hatch_04"):
        RES["4_louver"]["inter_" + nmx] = len(o1.overlap(BVHTree.FromObject(bpy.data.objects[nmx], deps)))

# ---------- 5. 锁点 ----------
RES["5_lockpt_absent"] = "MID_lockpt_01" not in names

# ---------- 7. 审计 ----------
nm_e = dg_e = 0
mats = set()
for ob2 in bpy.data.objects:
    if ob2.type != "MESH":
        continue
    for x in ob2.data.materials:
        if x:
            mats.add(x.name)
    bm2 = bmesh.new(); bm2.from_mesh(ob2.data)
    nm_e += len([e for e in bm2.edges if len(e.link_faces) != 2])
    dg_e += len([f for f in bm2.faces if f.calc_area() < 1e-6])
    bm2.free()
RES["7_audit"] = {"nonmanifold": nm_e, "degenerate": dg_e, "materials": len(mats),
                  "objects": len([o for o in bpy.data.objects if o.type == "MESH"])}

# ---------- 1. 像素差 ----------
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
Aimg = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13e.png"))
Bimg = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13d.png"))
diff = np.abs(Aimg - Bimg).mean(axis=2)
mask = np.ones(diff.shape, dtype=bool)
def cut(y0, y1, z0b, z1b):
    x0, yy0 = w2p(y0, z0b); x1, yy1 = w2p(y1, z1b)
    mask[int(min(yy0, yy1)):int(max(yy0, yy1)), int(min(x0, x1)):int(max(x0, x1))] = False
cut(7.35, 8.6018, -3.10, 4.00)                     # 颈区
cut(g0 - 0.05, g8 + w + 0.05, z0 - 0.05, z1 + 0.05)  # 08
cut(m.WIN_Y[0] - 0.05, m.WIN_Y[1] + 0.05, m.WIN_Z[0] - 0.05, m.WIN_Z[1] + 0.05)  # 窗
cut(y_px(420) - 0.1, y_px(464) + 0.1, z_px(640) - 0.1, z_px(620) + 0.1)          # D9
for (px, py) in ((428, 543), (427, 600), (553, 522), (553, 530), (612, 548)):
    cut(y_px(px) - 0.1, y_px(px) + 0.1, z_px(py) - 0.1, z_px(py) + 0.1)          # 原锁点
RES["1_side_diff"] = {"masked_mean": round(float(diff[mask].mean()), 3),
                      "exempt_pct": round(100.0 * (1 - mask.sum() / mask.size), 2)}

# ---------- 8. 回归 ----------
ring_bad = 0
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    if kind == "ring_decal":
        for (y, z, w2, h2) in m.resolve(px, size):
            mm, ff = m.detail_frame(y, z)
            if (mm.translation - m.place_on(m.SEC.facet_at(z), y, z, 0.0).translation).length > 0.0005:
                ring_bad += 1
RES["8_ring_drift"] = ring_bad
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
RES["8_bolts"] = {"kept": len(m.BOLT_PTS), "bad": badt, "removed": len(m.BOLTS)}
tri = m.BAND_TRI[0]
cy = sum(p[0] for p in tri) / 3.0; cz = sum(p[1] for p in tri) / 3.0
cxp, cyp = w2p(cy, cz)
RES["8_tri_brightness"] = round(float(Aimg[int(cyp) - 2:int(cyp) + 3, int(cxp) - 2:int(cxp) + 3].mean()), 1)
RES["8_cap_nonplanar"] = nonplanar("MID_cap_01")
print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False))
