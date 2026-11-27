"""L1 v2：用 measured_v2 的干净轮廓放样。"""
import bpy, json, math, os, sys
import numpy as np
sys.path.insert(0, r'X:\General-Project\Space-Ship')
import spec

MEAS = r"X:\General-Project\Space-Ship\ref\measured_v2.json"
OUT = r"X:\General-Project\Space-Ship\renders\blockout"
os.makedirs(OUT, exist_ok=True)
m = json.load(open(MEAS, encoding="utf-8"))
side, top = m["side"], m["top"]

def smooth(v, k=7):
    if k <= 1: return v
    pad = k // 2
    vv = np.pad(v, pad, mode="edge")
    ker = np.ones(k) / k
    return np.convolve(vv, ker, mode="valid")

def sample(cols, n):
    a = np.array(cols, dtype=float)
    a = a[np.argsort(a[:, 0])]
    xs, ts, bs = a[:, 0], a[:, 1], a[:, 2]
    ts, bs = smooth(ts), smooth(bs)
    xi = np.linspace(xs.min(), xs.max(), n)
    return np.interp(xi, xs, ts), np.interp(xi, xs, bs)

N = 80
s_top, s_bot = sample(side["cols"], N)
p_top, p_bot = sample(top["cols"], N)

SIDE_Y0, SIDE_H = 458.0, 237.0
def z_of(py):
    return spec.Z_TOP - (py - SIDE_Y0) * (spec.H / SIDE_H)

zs_t, zs_b = z_of(s_top), z_of(s_bot)
hs = np.maximum(zs_t - zs_b, 0.25)
cz = 0.5 * (zs_t + zs_b)

# 俯视宽度：中心线取每列中点的中位数，半宽 = 上下差的一半
pmid = 0.5 * (p_top + p_bot)
center_px = float(np.median(pmid))
hw = 0.5 * (p_bot - p_top) * spec.M_PER_PX
hw = np.clip(hw, 0.15, spec.W_MAX / 2.0)
ys = np.linspace(spec.Y_NOSE, spec.Y_TAIL, N)

def sect(a, b, npts=28, p=3.0):
    o = []
    for k in range(npts):
        th = 2.0 * math.pi * k / npts
        c, s = math.cos(th), math.sin(th)
        o.append((a * (abs(c) ** (2.0/p)) * (1 if c >= 0 else -1),
                  b * (abs(s) ** (2.0/p)) * (1 if s >= 0 else -1)))
    return o

NP = 28
verts, faces = [], []
for i in range(N):
    for (dx, dz) in sect(hw[i], hs[i] * 0.5, NP):
        verts.append((float(dx), float(ys[i]), float(cz[i] + dz)))
for i in range(N - 1):
    a, b = i*NP, (i+1)*NP
    for k in range(NP):
        k2 = (k+1) % NP
        faces.append((a+k, a+k2, b+k2, b+k))
faces.append(tuple(range(NP-1, -1, -1)))
L0 = (N-1)*NP
faces.append(tuple(L0+k for k in range(NP)))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
me = bpy.data.meshes.new("HULL_L1")
me.from_pydata(verts, [], faces)
me.update()
ob = bpy.data.objects.new("HULL_L1", me)
bpy.context.collection.objects.link(ob)
mat = bpy.data.materials.new("M_CLAY"); mat.use_nodes = True
b = mat.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.60, 0.60, 0.62, 1)
b.inputs["Roughness"].default_value = 0.62
ob.data.materials.append(mat)

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.02, 0.02, 0.02)
sc.display.shading.show_cavity = False
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 1.0, 1.0, 1)

def mk(name, loc, rot, scale):
    cd = bpy.data.cameras.new(name); cd.type = "ORTHO"; cd.ortho_scale = scale
    c = bpy.data.objects.new(name, cd); c.location = loc; c.rotation_euler = rot
    bpy.context.collection.objects.link(c); return c

# 正交尺度按各视图实测像素纵横比设定，便于与参考图逐像素对齐
SIDE_ASP = 834.0 / 237.0
FRONT_ASP = 354.0 / 244.0
cams = {
  "side":  (mk("cs", (-120, 0, 0), (math.radians(90), 0, math.radians(-90)), spec.L * 1.02), (1668, int(1668 / SIDE_ASP))),
  "top":   (mk("ct", (0, 0, 120), (0, 0, 0), spec.L * 1.02), (1668, int(1668 * (319.0/833.0)))),
  "front": (mk("cf", (0, -120, 0), (math.radians(90), 0, 0), spec.L * 1.02), (1668, int(1668 / FRONT_ASP))),
}
res = {}
for k, (c, (rx, ry)) in cams.items():
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = rx, max(ry, 8)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    fp = os.path.join(OUT, "sil_" + k + ".png")
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    res[k] = fp
print("DSH_RESULT " + json.dumps({"shots": res, "hmax": float(hs.max()), "wmax": float(hw.max()*2), "center_px": center_px}))