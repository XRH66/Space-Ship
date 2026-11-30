# -*- coding: utf-8 -*-
"""mid08 v11 自测与出图：side 像素差 / 正视截面 / 截面开口 / outline / _inner / _front / _diff

用法: blender -b build/samples/_archive/mid08_v11.blend --factory-startup \
        --python tools/checks_mid08_v11.py -- mid08_v11
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec

M = spec.MID08
XO = M["x_out"]; ZT = M["z_top"]; ZB = M["z_bot"]
MPX = spec.M_PER_PX
OUT = os.path.join(ROOT, "renders", "sample")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = ARGV[0] if ARGV else "mid08_v11"
scene = bpy.context.scene
RES = {}


def lin2srgb(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1.0 / 2.4) - 0.055)


def load_png(path):
    img = bpy.data.images.load(path)
    W, H = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    bpy.data.images.remove(img)
    return px


def save_png(arr, path):
    arr = np.ascontiguousarray(arr.astype(np.float32))
    H, W = arr.shape[:2]
    img = bpy.data.images.new("out_tmp", width=W, height=H, alpha=True)
    img.pixels = arr.ravel().tolist()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def eval_bbox():
    dg = bpy.context.evaluated_depsgraph_get()
    lo = [1e9] * 3; hi = [-1e9] * 3
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        oe = ob.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = oe.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
        oe.to_mesh_clear()
    return lo, hi


lo, hi = eval_bbox()
cx = 0.5 * (lo[0] + hi[0]); cy = 0.5 * (lo[1] + hi[1]); cz = 0.5 * (lo[2] + hi[2])

# ---------------------------------------------------------------- 相机/渲染
cam = bpy.data.objects["CAM"]
scene.camera = cam
scene.render.engine = "CYCLES"
scene.cycles.samples = 128
scene.cycles.use_adaptive_sampling = False
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_percentage = 100


def pose(loc, target, ortho=None, lens=40.0, fit="VERTICAL"):
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
        cam.data.sensor_fit = fit
        cam.data.shift_x = 0.0
        cam.data.shift_y = 0.0
    else:
        cam.data.lens = lens
        cam.data.sensor_fit = "AUTO"
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def render(path, W, H):
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


# ---------------- _inner：从 -X 侧上方（与 _oblique 同一套灯，不加灯）
d = Vector((-0.62, -0.62, 0.46)).normalized()
pose(Vector((cx, cy, cz)) + d * 26.0, (cx, cy, cz), lens=40.0)
RES["inner"] = render(os.path.join(OUT, NAME + "_inner.png"), 1280, 720)

# ---------------- _front：左参考正视局部 | 右模型同窗口
REF = os.path.join(ROOT, "spaceship_3view.jpg")
rx0, rx1, ry0, ry1 = 950, 1010, 490, 660
X1 = XO - spec.front_frac(rx0) * spec.mid08_depth(560.0)      # 参考左边界 -> 世界 X（大）
X0 = XO - spec.front_frac(rx1) * spec.mid08_depth(560.0)      # 参考右边界 -> 世界 X（小）
Z1 = spec.z_of_px(ry0); Z0 = spec.z_of_px(ry1)
PW = 280; PH = 1000
pose((0.5 * (X0 + X1), lo[1] - 30.0, 0.5 * (Z0 + Z1)), (0.5 * (X0 + X1), 0.0, 0.5 * (Z0 + Z1)),
     ortho=(Z1 - Z0))
RES["front_model"] = render(os.path.join(OUT, NAME + "_front_model.png"), PW, PH)
modp = load_png(RES["front_model"])[:, :, :4]
modp = modp[:, ::-1, :]        # 正视机位 +X 在右，翻成参考图的朝向（外立面在左）
ref = load_png(REF)
Hr, Wr = ref.shape[:2]
crop = ref[Hr - ry1:Hr - ry0, rx0:rx1].copy()
iy = (np.linspace(0, crop.shape[0] - 1, PH)).astype(int)
ix = (np.linspace(0, crop.shape[1] - 1, PW)).astype(int)
left = crop[iy][:, ix]
gap = 12
panel = np.ones((PH, PW * 2 + gap, 4), dtype=np.float32)
panel[:, :PW] = left[:, :, :4]
panel[:, PW + gap:] = modp
RES["front_panel"] = "renders/sample/%s_front.png" % NAME
save_png(panel, os.path.join(OUT, NAME + "_front.png"))

# ---------------- side 像素差：v10b vs v11（同机位）
pose((hi[0] + 30.0, cy, cz), (hi[0], cy, cz), ortho=(hi[1] - lo[1]) + 1.6, fit="HORIZONTAL")
# 行 -> z 标定（正交、无 shift：竖直方向线性）
Wp, Hp = 1280, 720
scene.render.resolution_x = Wp; scene.render.resolution_y = Hp
bpy.context.view_layer.update()


def v_of(z):
    from bpy_extras.object_utils import world_to_camera_view
    return world_to_camera_view(scene, cam, Vector((XO, cy, z))).y * Hp


ortho_side = (hi[1] - lo[1]) + 1.6
Yext = ortho_side * Hp / Wp          # sensor_fit=HORIZONTAL -> 竖向可视高度
rows_up = (np.arange(Hp) + 0.5) / Hp  # 图像像素自下而上（像素中心）
def zrow(r_up):
    return cz + (r_up - 0.5) * Yext
z_bandA = (spec.z_of_px(535.0), spec.z_of_px(503.0))     # 上斜面明暗带
z_bandB = (spec.z_of_px(641.0), spec.z_of_px(614.0))     # 下斜面明暗带

a = load_png(os.path.join(OUT, "mid08_v10b_side.png"))
b = load_png(os.path.join(OUT, NAME + "_side.png"))
if a.shape != b.shape:
    RES["diff"] = "SIZE_MISMATCH %s %s" % (a.shape, b.shape)
else:
    dA = np.abs(lin2srgb(a[:, :, :3]) - lin2srgb(b[:, :, :3])).mean(axis=2) * 255.0
    zr = np.array([zrow(r) for r in rows_up])
    m_band = ((zr >= z_bandA[0]) & (zr <= z_bandA[1])) | ((zr >= z_bandB[0]) & (zr <= z_bandB[1]))
    frozen_rows = ~m_band
    RES["diff_frozen_mean"] = round(float(dA[frozen_rows].mean()), 3)
    RES["diff_frozen_p99"] = round(float(np.percentile(dA[frozen_rows], 99)), 3)
    RES["diff_frozen_max"] = round(float(dA[frozen_rows].max()), 3)
    RES["diff_band_mean"] = round(float(dA[m_band].mean()), 3)
    RES["diff_all_mean"] = round(float(dA.mean()), 3)
    # 冻结带内逐行均值（找最大偏差行）
    rm = dA[frozen_rows].mean(axis=1)
    worst = int(np.argmax(rm))
    rows_idx = np.nonzero(frozen_rows)[0]
    RES["diff_frozen_worst_row"] = [int(rows_idx[worst]), round(float(rm[worst]), 2),
                                    round(float(zrow(rows_idx[worst])), 3)]
    heat = np.zeros((Hp, Wp, 4), dtype=np.float32)
    heat[:, :, 3] = 1.0
    g = np.clip(dA * 8.0, 0, 255) / 255.0
    heat[:, :, 0] = np.clip(dA / 40.0, 0, 1)
    heat[:, :, 1] = g * 0.55
    heat[:, :, 2] = g * 0.55
    # 两条允许带用暗绿描边
    for zz in (z_bandA[0], z_bandA[1], z_bandB[0], z_bandB[1]):
        r = int(round((0.5 + (zz - cz) / Yext) * Hp))
        if 0 <= r < Hp:
            heat[max(0, r - 1):r + 2, :, 1] = 0.35
            heat[max(0, r - 1):r + 2, :, 0] *= 0.4
    RES["diff"] = "renders/sample/%s_diff.png" % NAME
    save_png(heat, os.path.join(OUT, NAME + "_diff.png"))

# ---------------- 截面：Y = 侧视 x560 处逐点误差（px）
y560 = spec.y_of(spec.t_of_px(560.0))
SEC = ("MID_armor_shoulder_01", "MID_armor_band_01", "MID_armor_band_02",
       "MID_frame_01", "MID_armor_up_01", "MID_armor_mid_01")
pts = []
for nm in SEC:
    ob = bpy.data.objects.get(nm)
    if ob is None:
        continue
    for v in ob.data.vertices:
        if abs(v.co.y - y560) < 0.02:
            pts.append((v.co.x, v.co.z))
d560 = spec.mid08_depth(560.0)
errs = []
for (fx, fy) in M["shell_profile_px"]:
    wx = XO - spec.front_frac(fx) * d560
    wz = spec.front_z(fy)
    dd = min(math.hypot(wx - a2, wz - b2) for a2, b2 in pts) if pts else 9.99
    errs.append(round(dd / MPX, 2))
RES["section_err_px"] = errs
RES["section_err_max_px"] = max(errs)

# 截面开口：从 -X 打射线
dg = bpy.context.evaluated_depsgraph_get()
rays = []
for z in (3.0, 2.0, 1.0, 0.0, -1.0, -2.0, -2.8):
    ok, loc, nor, idx, hob, mtx = scene.ray_cast(dg, Vector((-60.0, y560, z)), Vector((1.0, 0.0, 0.0)))
    rays.append({"z": z, "hit": (hob.name if hob else None), "x": (round(loc.x, 3) if ok else None)})
RES["inner_rays"] = rays
RES["inner_ray_ok"] = all((r["hit"] or "").startswith(("MID_bay", "MID_frame", "MID_mount", "MID_liner")) for r in rays)

# ---------------- outline：outline_px 外模型点
poly = [(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["outline_px"]]
y_max = spec.y_of(spec.t_of_px(616.5)) + 0.005


def seg_dist(p, a2, b2):
    px, pz = p
    ax, az = a2; bx, bz = b2
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def inside(p, pg):
    x, y = p
    c = False
    n = len(pg)
    for i in range(n):
        x0, y0 = pg[i]; x1, y1 = pg[(i + 1) % n]
        if ((y0 > y) != (y1 > y)) and (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0):
            c = not c
    return c


dgc = bpy.context.evaluated_depsgraph_get()
cloud = []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    oe = ob.evaluated_get(dgc); me = oe.to_mesh()
    for v in me.vertices:
        w = oe.matrix_world @ v.co
        if w.y <= y_max:
            cloud.append((w.y, w.z))
    for f in me.polygons:
        c = oe.matrix_world @ f.center
        if c.y <= y_max:
            cloud.append((c.y, c.z))
    oe.to_mesh_clear()
out_pts = [p for p in cloud if not inside(p, poly)]
worst = max([seg_dist(p, poly[0], poly[1]) for p in out_pts], default=0.0)
worst = 0.0
ex = []
for p in out_pts:
    dd = min(seg_dist(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
    if dd > worst:
        worst = dd; ex = [round(p[0], 3), round(p[1], 3)]
RES["outline_outside_points"] = len(out_pts)
RES["outline_outside_max_px"] = round(worst / MPX, 2)
RES["outline_outside_worst"] = ex

# ---------------- 材质 / 对象
mats = sorted({s.material.name for ob in bpy.data.objects if ob.type == "MESH" for s in ob.material_slots if s.material})
RES["materials"] = mats
RES["objects"] = [ob.name for ob in bpy.data.objects if ob.type == "MESH"]
RES["bbox"] = [[round(v, 3) for v in lo], [round(v, 3) for v in hi]]
print("DSH_CHECK " + json.dumps(RES, ensure_ascii=False))
