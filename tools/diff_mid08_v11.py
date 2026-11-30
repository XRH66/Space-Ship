# -*- coding: utf-8 -*-
"""mid08 v10b 与 v11 同 side 机位像素差（固定相机，两个 blend 各渲一次）

用法: blender -b --factory-startup --python tools/diff_mid08_v11.py -- mid08_v11 mid08_v10b
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec
from tools.asset_paths import resolve_asset

M = spec.MID08
W, H = 1280, 720
# 固定 side 机位（两版同一机位；取两版并集包络，数值见报告）
CY, CZ, ORTHO = 2.978, 0.428, 16.05
EXCLUDE = ((spec.z_of_px(535.0), spec.z_of_px(503.0)),    # 上斜面明暗带
           (spec.z_of_px(641.0), spec.z_of_px(614.0)))    # 下斜面明暗带
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAMES = ARGV or ["mid08_v11", "mid08_v10b"]
TMP = os.path.join(ROOT, "_probe")


def lin2srgb(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1.0 / 2.4) - 0.055)


def load_png(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px


def save_png(arr, path):
    arr = np.ascontiguousarray(arr.astype(np.float32))
    h, w = arr.shape[:2]
    img = bpy.data.images.new("tmp_out", width=w, height=h, alpha=True)
    img.pixels = arr.ravel().tolist()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


shots = {}
for nm in NAMES:
    bpy.ops.wm.open_mainfile(filepath=resolve_asset(f"build/samples/{nm}.blend"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 128
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects["CAM"]
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ORTHO
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.shift_x = 0.0
    cam.data.shift_y = 0.0
    cam.location = (20.0, CY, CZ)
    cam.rotation_euler = (Vector((0.0, CY, CZ)) - Vector((20.0, CY, CZ))).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(TMP, "side_fixed_%s.png" % nm)
    scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    shots[nm] = p

a = load_png(shots[NAMES[0]])
b = load_png(shots[NAMES[1]])
d = np.abs(lin2srgb(a[:, :, :3]) - lin2srgb(b[:, :, :3])).mean(axis=2) * 255.0
yext = ORTHO * H / W
rows = (np.arange(H) + 0.5) / H
zr = CZ + (rows - 0.5) * yext
in_band = np.zeros(H, dtype=bool)
for z0, z1 in EXCLUDE:
    in_band |= (zr >= z0) & (zr <= z1)
res = {}
res["camera"] = {"ortho_scale": ORTHO, "cy": CY, "cz": CZ, "res": [W, H]}
res["band_z"] = [[round(z0, 3), round(z1, 3)] for z0, z1 in EXCLUDE]
res["frozen_mean"] = round(float(d[~in_band].mean()), 3)
res["frozen_p99"] = round(float(np.percentile(d[~in_band], 99)), 3)
res["frozen_max"] = round(float(d[~in_band].max()), 3)
res["band_mean"] = round(float(d[in_band].mean()), 3)
res["all_mean"] = round(float(d.mean()), 3)
rm = d[~in_band].mean(axis=1)
idx = np.nonzero(~in_band)[0]
w_i = int(idx[int(np.argmax(rm))])
res["worst_row"] = {"row_from_bottom": w_i, "z": round(float(zr[w_i]), 3), "mean": round(float(rm.max()), 2)}
res["rows_frozen"] = int((~in_band).sum())
res["rows_band"] = int(in_band.sum())
heat = np.zeros((H, W, 4), dtype=np.float32)
heat[:, :, 3] = 1.0
heat[:, :, 0] = np.clip(d / 40.0, 0, 1)
g = np.clip(d * 8.0, 0, 255) / 255.0
heat[:, :, 1] = g * 0.55
heat[:, :, 2] = g * 0.55
for z0, z1 in EXCLUDE:
    for zz in (z0, z1):
        r = int(round((0.5 + (zz - CZ) / yext) * H))
        if 0 <= r < H:
            heat[max(0, r):r + 2, :, 1] = 0.45
            heat[max(0, r):r + 2, :, 0] *= 0.35
out = os.path.join(ROOT, "renders", "sample", NAMES[0] + "_diff.png")
save_png(heat, out)
res["diff_png"] = os.path.relpath(out, ROOT)
res["shots"] = [os.path.relpath(shots[n], ROOT) for n in NAMES]
print("DSH_DIFF " + json.dumps(res, ensure_ascii=False))
