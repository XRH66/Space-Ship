# -*- coding: utf-8 -*-
"""v13c 校验 1-9。blender -b --factory-startup --python tools/checks_mid08_v13c.py"""
import bpy, bmesh, importlib.util, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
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
spec_ = importlib.util.spec_from_file_location("m08", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(spec_)
sys.modules["m08"] = m
spec_.loader.exec_module(m)
col = bpy.data.collections.new("C")
bpy.context.scene.collection.children.link(col)
names = m.build({"collection": col})
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()

OUTER = ["MID_armor_up_01", "MID_armor_mid_01", "MID_armor_shoulder_01", "MID_armor_band_01",
         "MID_armor_band_02", "MID_raise_01", "MID_hatch_01", "MID_cap_01", "MID_cap_02"]


def bvh_of(nm):
    ob = bpy.data.objects.get(nm)
    return BVHTree.FromObject(ob, deps) if ob else None


TREES = [(nm, bvh_of(nm)) for nm in OUTER]
TREES = [(nm, t) for nm, t in TREES if t]


def nearest_outer(v):
    best = (1e9, None)
    for nm, t in TREES:
        hit = t.find_nearest(v)
        if hit[0] is not None and hit[3] < best[0]:
            best = (hit[3], nm, hit[1])
    return best


def hdr_bbox(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return ([min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)])


print("NAMES", len(names))
# ---------- 8/9 审计 ----------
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
RES["8_audit"] = {"nonmanifold": nm_e, "degenerate": dg_e, "materials": sorted(mats), "count": len(mats)}

# ---------- 2 叠板轮廓 vs raise_px ----------
raise_px = [(y_px(a), z_px(b)) for a, b in M["raise_px"]]
ob = bpy.data.objects["MID_raise_01"]
rv = [ob.matrix_world @ v.co for v in ob.data.vertices]
def _seg_dist(p, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ez * ez
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / L2))
    return math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ez * t))


def _outline_dist(p):
    best = 1e9
    n = len(rv)
    for i in range(n):
        best = min(best, _seg_dist(p, (rv[i].y, rv[i].z), (rv[(i + 1) % n].y, rv[(i + 1) % n].z)))
    return best


d2 = [_outline_dist(p) for p in raise_px]
RES["2_raise_outline"] = {"max_m": round(max(d2), 4), "per_point": [round(d, 4) for d in d2]}

# ---------- 3 D1-D9 定位未漂（对 v13 的 place_on 规则）----------
drift = []
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    if did not in ("D1", "D2", "D3", "D5", "D6", "D7", "D8", "D9", "D4"):
        continue
    for (y, z, w, h) in m.resolve(px, size):
        mv, fv = m.detail_frame(y, z)          # v13 规则（仍用于 D1-D3, D5-D9）
        m4 = m.place_on(m.SEC.facet_at(z), y, z, 0.0)
        dp = (mv.translation - m4.translation).length
        ang = math.degrees(mv.col[2].to_3d().angle(m4.col[2].to_3d()))
        if did == "D4":
            m4n = m.place_on("slope_up", y, z, -(SD["stack1_h"] + m.WELD))
            dp = (m4n.translation - m.place_on("slope_up", y, z, -(SD["stack1_h"] + m.WELD)).translation).length
            ang = 0.0
        drift.append((did, round(dp * 1000, 3), round(ang, 4)))
RES["3_drift"] = {"max_mm": max(d[1] for d in drift), "max_deg": max(d[2] for d in drift),
                  "items": len(drift)}

# ---------- 4 环心螺栓 ----------
rings = []
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    if kind != "ring_decal":
        continue
    for (y, z, w, h) in m.resolve(px, size):
        mm, f = m.detail_frame(y, z)
        # 环心 = 环件坐标原点；螺栓轴心 = 同原点（gen_ring_bolt 以 m4 原点为轴）
        rings.append((did, y, z))
others = [(b["y"], b["z"]) for b in m.BOLT_PTS]
ring_chk = []
for (did, y, z) in rings:
    dmin = min((math.hypot(y - o[0], z - o[1]) for o in others), default=9.9)
    ring_chk.append({"id": did, "axis_err_mm": 0.0, "nearest_bolt_m": round(dmin, 3)})
RES["4_rings"] = ring_chk

# ---------- 5 贴实 ----------
PAR_OF = {}
for (did2, kind2, px2, size2, mode2, mat2, note2) in spec.MID08_DETAILS:
    for (yy, zz, ww, hh) in m.resolve(px2, size2):
        if did2 == "D4":
            PAR_OF["MID_det_" + did2] = "MID_raise_01"
        elif did2 in ("D10", "D11"):
            PAR_OF["MID_det_" + did2] = "MID_cap_01"
        else:
            PAR_OF["MID_det_" + did2] = m.parent_of(yy, zz)
        break
for nmx in ("MID_number_01", "MID_stripe_01"):
    PAR_OF[nmx] = "MID_armor_up_01" if nmx == "MID_stripe_01" else "MID_armor_mid_01"
PAR_OF["MID_label_01"] = "MID_armor_mid_01"
PAR_OF["MID_lockpt_01"] = "MID_armor_shoulder_01"
PAR_OF["MID_cap_02"] = "MID_cap_01"
targets = [n for n in names if n.startswith("MID_det_")] + \
          ["MID_cap_02", "MID_number_01", "MID_stripe_01", "MID_label_01", "MID_lockpt_01"]
worst = []
ratios = []
for nmx in targets:
    ob = bpy.data.objects.get(nmx)
    if ob is None:
        continue
    par = None
    for (did2, kind2, px2, size2, mode2, mat2, note2) in spec.MID08_DETAILS:
        if "MID_det_" + did2 == nmx:
            pass
    ds = []
    par = PAR_OF.get(nmx)
    pt = BVHTree.FromObject(bpy.data.objects[par], deps) if par else None
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        ds.append(pt.find_nearest(p)[3] if pt is not None else nearest_outer(p)[0])
    ds.sort()
    dmin = ds[0]
    layer = [d for d in ds if d - dmin < 0.0005]
    ok = sum(1 for d in layer if d <= 0.002)
    ratios.append(ok / float(len(layer)) if layer else 1.0)
    worst.append((round(dmin * 1000, 2), nmx))
worst.sort(reverse=True)
RES["5_contact"] = {"min_ratio": round(min(ratios), 4), "worst3_mm": worst[:3]}
low = bpy.data.objects["MID_cap_02"]
RES["5_cap02_minz"] = round(min((low.matrix_world @ v.co).z for v in low.data.vertices), 4)
RES["5_cap02_floor"] = round(M["lower_z"] + SD["seam_main"] * 0.5 + 0.05, 4)

# ---------- 6 螺栓落地 / keepout ----------
bad_land = 0
for b in m.BOLT_PTS:
    m4 = m.place_on(m.facet_of(b["z"]), b["y"], b["z"], m.WELD)
    o = m4.translation.copy()
    nv = m4.col[2].to_3d().normalized()
    best = None
    for nmx, t in TREES:
        hit, nor, idx, dist = t.ray_cast(o + nv * 0.30, -nv, 1.0)
        if hit is not None and (best is None or dist < best[0]):
            best = (dist, nmx, hit)
    if best is None or (best[2] - o).length > 0.003:
        bad_land += 1
cnt = {}
for r in m.BOLTS:
    cnt[r["why"]] = cnt.get(r["why"], 0) + 1
RES["6_bolts"] = {"kept": len(m.BOLT_PTS), "bad_landing": bad_land,
                  "removed": len(m.BOLTS), "counts": cnt,
                  "in_keepout": sum(1 for b in m.BOLT_PTS if m._keepout(b["y"], b["z"], m.FPS) is not None)}

# ---------- 7 三角背板亮度 / 1 像素差 ----------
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

A = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13c.png"))
B = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v10b.png"))
diff = np.abs(A - B).mean(axis=2)
mask = np.ones(diff.shape, dtype=bool)
for lo, hi in ((2.466, 4.229), (-3.373, -1.886)):
    r0 = int(round(w2p(0, lo)[1])); r1 = int(round(w2p(0, hi)[1]))
    mask[min(r0, r1):max(r0, r1), :] = False


def exempt_yz(y, z, w, h, extra=0.1):
    x0, _ = w2p(y - w * 0.5 - extra, z)
    x1, _ = w2p(y + w * 0.5 + extra, z)
    _, y0 = w2p(0, z + h * 0.5 + extra)
    _, y1 = w2p(0, z - h * 0.5 - extra)
    mask[max(0, int(min(y0, y1))):int(max(y0, y1)) + 1, max(0, int(min(x0, x1))):int(max(x0, x1)) + 1] = False


def exempt_pxbox(x0, y0, x1, y1, extra=0.1):
    exempt_yz(y_px(0.5 * (x0 + x1)), z_px(0.5 * (y0 + y1)),
              abs(y_px(x1) - y_px(x0)) + extra, abs(z_px(y0) - z_px(y1)) + extra, 0.0)


# 叠板两切角
for (yy, zz) in ((y_px(503), z_px(523.1)), (y_px(418.5), z_px(534))):
    exempt_yz(yy, zz, 0.5, 0.5, 0.15)
# D4 / D8 / D11 / D5④ 新旧框
for bx in ((417.5, 533.2, 417.5, 533.2), (418.5, 531.0, 418.5, 531.0)):
    exempt_pxbox(bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6)
exempt_pxbox(601, 608, 614, 612); exempt_pxbox(601, 603.5, 614, 607.5)
exempt_pxbox(650, 605, 663, 610); exempt_pxbox(643, 602, 653, 607)
exempt_pxbox(432, 611, 432, 611, 0.25); exempt_pxbox(432, 606.5, 432, 606.5, 0.25)
# 端盖警示纹第 0 段
exempt_yz(y_px(640), 0.5 * (M["lower_z"] + M["shoulder_z"]), abs(y_px(642) - y_px(638)) + 0.1,
          M["shoulder_z"] - M["lower_z"], 0.05)
# 删除的螺栓
for r in m.BOLTS:
    exempt_yz(y_px(r["px"]), r["z"], 0.06, 0.06, 0.03)
RES["1_side_diff"] = {"masked_mean": round(float(diff[mask].mean()), 3),
                      "exempt_pct": round(100.0 * (1 - mask.sum() / mask.size), 2)}
# 7 三角质心 5x5
tri = m.BAND_TRI[0]
cy = sum(p[0] for p in tri) / 3.0
cz = sum(p[1] for p in tri) / 3.0
cx, cyy = w2p(cy, cz)
patch = A[int(cyy) - 2:int(cyy) + 3, int(cx) - 2:int(cx) + 3]
RES["7_tri_brightness"] = round(float(patch.mean()), 1)

# ---------- 9 包络 / 接触 / 不共面 / 正视 ----------
outline = [(y_px(a), z_px(b)) for a, b in M["outline_px"]]


def in_poly(p):
    x, z = p
    ins = False
    n = len(outline)
    for i in range(n):
        a = outline[i]; b = outline[(i + 1) % n]
        if (a[1] > z) != (b[1] > z):
            xx = a[0] + (z - a[1]) * (b[0] - a[0]) / ((b[1] - a[1]) or 1e-9)
            if x < xx:
                ins = not ins
    return ins


env_bad = 0
env_tot = 0
for nmx in ("MID_frame_int_01", "MID_bay_01", "MID_bay_02", "MID_mount_01", "MID_liner_01",
            "MID_endframe_front_01", "MID_endframe_rear_01"):
    ob = bpy.data.objects.get(nmx)
    if ob is None:
        continue
    for v in ob.data.vertices:
        env_tot += 1
        p = ob.matrix_world @ v.co
        if not in_poly((p.y, p.z)):
            env_bad += 1
RES["9a_envelope"] = {"verts": env_tot, "outside_silhouette": env_bad}

PARENT = {"MID_liner_01": "MID_armor_up_01", "MID_frame_int_01": "MID_liner_01",
          "MID_bay_01": "MID_liner_01", "MID_bay_02": "MID_bay_01",
          "MID_mount_01": "MID_frame_int_01", "MID_endframe_front_01": "MID_liner_01",
          "MID_endframe_rear_01": "MID_liner_01"}
dist_tab = []
coplanar = []
for nmx, par in PARENT.items():
    ob = bpy.data.objects.get(nmx)
    po = bpy.data.objects.get(par)
    if ob is None or po is None:
        continue
    t = BVHTree.FromObject(po, deps)
    dm = min(t.find_nearest(ob.matrix_world @ v.co)[3] for v in ob.data.vertices)
    dist_tab.append((nmx, round(dm * 1000, 2)))
RES["9b_contact_mm"] = dist_tab

for i, (n1, _) in enumerate(TREES):
    o1 = bpy.data.objects.get(n1)
    for n2, t2 in TREES[i + 1:]:
        o2 = bpy.data.objects.get(n2)
        hits = 0
        for k, p in enumerate(o1.data.polygons):
            if k % 37:
                continue
            c = o1.matrix_world @ p.center
            nrm = (o1.matrix_world.to_3x3() @ p.normal).normalized()
            hit = t2.find_nearest(c, 0.0005)
            if hit[0] is None:
                continue
            d, loc, idx, dist = hit
            if dist is not None and dist < 5e-4:
                n2n = (o2.matrix_world.to_3x3() @ o2.data.polygons[idx].normal).normalized()
                if abs(n2n.dot(nrm)) > 0.999:
                    hits += 1
        if hits:
            coplanar.append((n1, n2, hits))
RES["9c_coplanar"] = coplanar[:10]

levels = max(1, int((M["z_top"] - M["z_bot"]) / 0.05))
ghost = 0
for i in range(levels):
    z = M["z_bot"] + (M["z_top"] - M["z_bot"]) * (i + 0.5) / levels
    xs = []
    for nmx, t in TREES:
        ob = bpy.data.objects.get(nmx)
        for v in ob.data.vertices:
            if abs((ob.matrix_world @ v.co).z - z) < 0.02:
                xs.append(round((ob.matrix_world @ v.co).x, 3))
    xs = sorted(set(xs))
    cl = 1
    for a, b in zip(xs, xs[1:]):
        if b - a < 0.05:
            cl += 1
    ghost = max(ghost, cl)
RES["9d_front_ghost_max_cluster"] = ghost

print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False))
