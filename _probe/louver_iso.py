"""隔离测试：只建一个百叶窗，三视图看清结构。"""
import bpy, bmesh, math, os, json, sys
import numpy as np
sys.path.insert(0, r'C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts')
import parts
from mathutils import Vector

OUT = r"X:\General-Project\Space-Ship\renders\preview"
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)

W, H, NB = 1.10, 2.30, 24
PITCH = (H * 0.80) / NB
ANG = math.radians(40.0)

def mat(n, c, r=0.5, mt=0.0):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = mt
    return m

M_FRAME = mat("F", (0.12, 0.12, 0.13), 0.4, 0.85)
M_BLADE = mat("B", (0.35, 0.35, 0.38), 0.3, 1.0)
M_WALL = mat("W", (0.05, 0.05, 0.06), 0.6, 0.2)

POLYS = []
def emit(ps, tag):
    for p in ps:
        POLYS.append((np.asarray(p[0], float), tag))

# 局部坐标系：x 向外，y 窗宽，z 窗高
P = lambda a, b, c: np.array([c, a, b])

hw, hh, ch = W/2, H/2, min(W, H) * 0.10
outer = [(-hw+ch, hh), (hw-ch, hh), (hw, hh-ch), (hw, -hh+ch),
         (hw-ch, -hh), (-hw+ch, -hh), (-hw, -hh+ch), (-hw, hh-ch)]
inner = [(a*0.86, b*0.86) for (a, b) in outer]

A = [P(a, b, 0.000) for (a, b) in outer]
B = [P(a, b, -0.052) for (a, b) in inner]
C = [P(a, b, -0.092) for (a, b) in inner]
emit(parts.quads(A, B, "frame"), "frame")
emit(parts.quads(B, C, "frame"), "frame")
emit([(np.array([P(a, b, -0.092) for (a, b) in inner]), "cav")], "cav")

# 叶片：宽度按 pitch 设计，保证搭接且不互相穿透
sw = PITCH / math.sin(ANG) * 1.20
for k in range(NB):
    vv = -H*0.40 + PITCH * (k + 0.5)
    half = sw / 2.0
    st = 0.012
    corners = []
    for su in (-0.5, 0.5):
        for sv in (-0.5, 0.5):
            bl = sv * half
            ln = su * st
            yy = vv + bl * math.cos(ANG) - ln * math.sin(ANG)
            zz = -0.070 + bl * math.sin(ANG) + ln * math.cos(ANG)
            corners.append(P(su * W * 0.80, yy, zz))
    q = np.array([corners[0], corners[1], corners[3], corners[2]])
    emit([(q, "blade")], "blade")

V, F = [], []
groups = {}
for verts, tag in POLYS:
    groups.setdefault(tag, []).append(verts)
MATS = {"frame": M_FRAME, "cav": M_WALL, "blade": M_BLADE}
for tag, plist in groups.items():
    V, F = [], []
    for arr in plist:
        b = len(V)
        for p in arr: V.append(tuple(float(x) for x in p))
        F.append(tuple(range(b, b + len(arr))))
    me = bpy.data.meshes.new(tag)
    me.from_pydata(V, [], [f for f in F if len(f) >= 3])
    me.validate()
    ob = bpy.data.objects.new(tag, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(MATS[tag])

sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"; prefs.get_devices()
for d in prefs.devices: d.use = (d.type == "OPTIX")
sc.cycles.device = "GPU"; sc.cycles.samples = 64
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.22, 0.26, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

def look_at(o, t):
    d = Vector(t) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

for nm, loc, en in [("k", (3, -2, 4), 900), ("f", (4, 2, 1), 300)]:
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = 3
    lo = bpy.data.objects.new(nm, ld); lo.location = loc
    look_at(lo, (0, 0, 0))
    bpy.context.collection.objects.link(lo)

cd = bpy.data.cameras.new("cam"); cd.lens = 55
cam = bpy.data.objects.new("cam", cd)
bpy.context.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x = 900; sc.render.resolution_y = 1100
sc.render.image_settings.file_format = "PNG"

shots = {}
for nm, loc, tgt in [("front", (5.0, 0.0, 0.0), (0, 0, 0)),
                     ("oblique", (4.2, -1.8, 1.6), (0, 0, -0.05)),
                     ("side", (1.2, -4.5, 0.6), (0, 0, -0.05))]:
    cam.location = loc
    look_at(cam, tgt)
    fp = os.path.join(OUT, "louver_%s.png" % nm)
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    shots[nm] = fp
print("DSH_RESULT " + json.dumps({"shots": shots, "n_blade": NB, "pitch": round(PITCH,4), "blade_w": round(sw,4)}))