"""L1 剪影体：侧视轮廓定高度、俯视轮廓定半宽，沿主轴放样超椭圆截面。"""
import bpy, json, math, os, sys
import numpy as np
sys.path.insert(0, r'X:\General-Project\Space-Ship')
import spec

MEAS = r"X:\General-Project\Space-Ship\ref\measured.json"
OUT = r"X:\General-Project\Space-Ship\renders\blockout"
os.makedirs(OUT, exist_ok=True)

m = json.load(open(MEAS, encoding="utf-8"))
side = m["side"]; top = m["top"]

def resample(cols, n):
    "cols: [[x, top, bot], ...] -> n 个均匀站的 (top, bot)"
    arr = np.array(cols, dtype=float)
    arr = arr[np.argsort(arr[:, 0])]
    xs, ts, bs = arr[:, 0], arr[:, 1], arr[:, 2]
    # 中值滤波去噪
    def med(v, k=15):
        pad = k // 2
        vv = np.pad(v, pad, mode="edge")
        return np.array([np.median(vv[i:i + k]) for i in range(len(v))])
    ts, bs = med(ts), med(bs)
    xi = np.linspace(xs.min(), xs.max(), n)
    return xi, np.interp(xi, xs, ts), np.interp(xi, xs, bs)

N = 72
_, s_top, s_bot = resample(side["cols"], N)
_, p_top, p_bot = resample(top["cols"], N)

SIDE_Y0, SIDE_H = 458.0, 238.0
Z_TOP, Z_BOT = spec.Z_TOP, spec.Z_BOTTOM
def z_of(ypix):
    return Z_TOP - (ypix - SIDE_Y0) * (spec.H / SIDE_H)

# 俯视：宽度取上下的对称差的一半；中心线取 bbox 中线
TOP_MID = 0.5 * (top["y0"] + top["y1"])
def half_w(top_pix, bot_pix):
    return 0.5 * (bot_pix - top_pix) * (spec.M_PER_PX) * (835.0 / top["w"])

zs_top = np.array([z_of(v) for v in s_top])
zs_bot = np.array([z_of(v) for v in s_bot])
hs = np.maximum(zs_top - zs_bot, 0.05)
cz = 0.5 * (zs_top + zs_bot)
hw = np.array([half_w(a, b) for a, b in zip(p_top, p_bot)])
hw = np.clip(hw, 0.05, spec.W_MAX / 2.0)

ys = np.array([spec.Y_NOSE + (i / (N - 1.0)) * spec.L for i in range(N)])

def sect(a, b, npts=24, p=3.2):
    out = []
    for k in range(npts):
        th = 2.0 * math.pi * k / npts
        c, s = math.cos(th), math.sin(th)
        x = a * (abs(c) ** (2.0 / p)) * (1 if c >= 0 else -1)
        z = b * (abs(s) ** (2.0 / p)) * (1 if s >= 0 else -1)
        out.append((x, z))
    return out

NP = 24
verts = []
for i in range(N):
    for (dx, dz) in sect(hw[i], hs[i] * 0.5, NP):
        verts.append((dx, ys[i], cz[i] + dz))
faces = []
for i in range(N - 1):
    a = i * NP; b = (i + 1) * NP
    for k in range(NP):
        k2 = (k + 1) % NP
        faces.append((a + k, a + k2, b + k2, b + k))
faces.append(tuple(range(NP - 1, -1, -1)))
last = (N - 1) * NP
faces.append(tuple(last + k for k in range(NP)))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

me = bpy.data.meshes.new("HULL_L1")
me.from_pydata(verts, [], faces)
me.update()
ob = bpy.data.objects.new("HULL_L1", me)
bpy.context.collection.objects.link(ob)

mat = bpy.data.materials.new("M_CLAY")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.62, 0.62, 0.62, 1)
bsdf.inputs["Roughness"].default_value = 0.6
ob.data.materials.append(mat)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.show_cavity = True
scene.world = bpy.data.worlds.new("W")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.63, 0.65, 0.67, 1)

def cam(name, loc, rot, scale):
    cd = bpy.data.cameras.new(name); cd.type = "ORTHO"; cd.ortho_scale = scale
    c = bpy.data.objects.new(name, cd); c.location = loc; c.rotation_euler = rot
    bpy.context.collection.objects.link(c)
    return c

shots = {
    "side":  (cam("cs", (-90, 0, 0), (math.radians(90), 0, math.radians(-90)), spec.L * 1.04), (1670, 476)),
    "top":   (cam("ct", (0, 0, 90),  (0, 0, 0), spec.L * 1.04), (1670, 640)),
    "front": (cam("cf", (0, -90, 0), (math.radians(90), 0, 0), spec.L * 1.04), (1670, 476)),
}
res = {}
for k, (c, (rx, ry)) in shots.items():
    scene.camera = c
    scene.render.resolution_x = rx; scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    fp = os.path.join(OUT, "l1_" + k + ".png")
    scene.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    res[k] = fp
print("DSH_RESULT " + json.dumps({"shots": res, "verts": len(verts), "faces": len(faces), "stats": {"hmin": float(hs.min()), "hmax": float(hs.max()), "wmax": float(hw.max()*2)}}))