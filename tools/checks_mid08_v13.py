# -*- coding: utf-8 -*-
"""v13 校验：像素差（含豁免）、细节计数/定位、切角背板亮度、审计。
用法: blender -b --factory-startup --python tools/checks_mid08_v13.py
"""
import bpy, bmesh, json, math, os, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
import spec
from tools.asset_paths import resolve_asset
M = spec.MID08
SD = spec.STANDARD
RES = {}

CAM = {"cy": 2.978, "cz": 0.428, "ortho": 16.05, "w": 1280, "h": 720}
PXM = CAM["w"] / CAM["ortho"]


def world_to_px(y, z):
    return (CAM["w"] * 0.5 + (y - CAM["cy"]) * PXM,
            CAM["h"] * 0.5 - (z - CAM["cz"]) * PXM)


def load_rgb(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    lin = px
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
    bpy.data.images.remove(img)
    return np.clip(srgb, 0, 1) * 255.0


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


# ---------- 1. side 像素差（豁免 08 / band 切角 / 11 个细节框 +0.1 m）----------
A = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v13.png"))
B = load_rgb(os.path.join(ROOT, "_probe/side_fixed_mid08_v10b.png"))
diff = np.abs(A - B).mean(axis=2)
H, W = diff.shape
mask = np.ones((H, W), dtype=bool)
for lo, hi in ((2.466, 4.229), (-3.373, -1.886)):
    p0 = int(round(world_to_px(0, lo)[1]))
    p1 = int(round(world_to_px(0, hi)[1]))
    mask[min(p0, p1):max(p0, p1), :] = False


def exempt(y, z, w, h, extra=0.1):
    x0 = int(round(world_to_px(y - w * 0.5 - extra, z)[0]))
    x1 = int(round(world_to_px(y + w * 0.5 + extra, z)[0]))
    y0 = int(round(world_to_px(0, z + h * 0.5 + extra)[1]))
    y1 = int(round(world_to_px(0, z - h * 0.5 - extra)[1]))
    mask[max(0, min(y0, y1)):max(0, max(y0, y1) + 1), max(0, min(x0, x1)):max(0, max(x0, x1) + 1)] = False


z0, z1 = M["num_z"]
h8 = z1 - z0
w8 = 0.62 * h8
tot8 = 2.0 * w8 + 0.12 * h8
nu0 = spec.y_of(M["num_t"][0])
nu1 = spec.y_of(M["num_t"][1])
g0 = nu0 + (nu1 - nu0 - tot8) * 0.5
exempt(g0 + tot8 * 0.5, 0.5 * (z0 + z1), tot8, h8)
jog = M["band_seam_jog"]
exempt(spec.y_of(spec.t_of_px(525.0)) + jog * 0.5, M["lower_z"] - jog * 0.5, jog, jog)
det_centers = []
for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
    for (y, z, w, h) in resolve(px, size):
        exempt(y, z, w, h)
        det_centers.append((did, y, z, w, h))
frozen = float(diff[mask].mean()) if mask.any() else -1.0
RES["1_side_diff_masked"] = round(frozen, 3)
RES["1_side_diff_p99_masked"] = round(float(np.percentile(diff[mask], 99)), 1)
RES["1_exempt_px_pct"] = round(100.0 * (1 - mask.sum() / float(H * W)), 2)

# ---------- 5. 审计 ----------
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13.blend"))
nm = dg = 0
mats = set()
names = []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    names.append(ob.name)
    for m in ob.data.materials:
        if m:
            mats.add(m.name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    nm += len([e for e in bm.edges if len(e.link_faces) != 2])
    for f in bm.faces:
        if f.calc_area() < 1e-6:
            dg += 1
    bm.free()
RES["5_audit"] = {"nonmanifold_edges": nm, "degenerate_faces": dg, "materials": sorted(mats)}
RES["5_material_count"] = len(mats)

# ---------- 2. 细节计数与定位 ----------
got = {}
err = []
for did, y, z, w, h in det_centers:
    ob = bpy.data.objects.get("MID_det_" + did)
    if ob is None:
        continue
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    ylo, yhi = min(v.y for v in vs), max(v.y for v in vs)
    zlo, zhi = min(v.z for v in vs), max(v.z for v in vs)
    dy = max(ylo - y, 0.0, y - yhi)
    dz = max(zlo - z, 0.0, z - zhi)
    got[did] = got.get(did, 0) + 1
    err.append(math.hypot(dy, dz))
RES["2_detail_objects"] = sorted([n for n in names if n.startswith("MID_det_")])
RES["2_count"] = len([n for n in names if n.startswith("MID_det_")])
RES["2_center_err_max_m"] = round(max(err), 4) if err else None

# ---------- 4. band 切角背板亮度 ----------
y0b = spec.y_of(spec.t_of_px(525.0)) + SD["seam_main"] * 0.5
zb = M["lower_z"] - SD["seam_main"] * 0.5
x0p = int(round(world_to_px(y0b - 0.05, 0)[0]))
x1p = int(round(world_to_px(y0b + jog + 0.05, 0)[0]))
y0p = int(round(world_to_px(0, zb + 0.05)[1]))
y1p = int(round(world_to_px(0, zb - jog - 0.05)[1]))
sub = A[min(y0p, y1p):max(y0p, y1p), min(x0p, x1p):max(x0p, x1p)].mean(axis=2)
flat = np.sort(sub.ravel())
k = max(1, int(len(flat) * 0.05))
RES["4_chamfer_dark_mean"] = round(float(flat[:k].mean()), 1)
RES["4_chamfer_dark_px"] = int((sub < 50).sum())
RES["4_chamfer_region_mean"] = round(float(sub.mean()), 1)

print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False))
