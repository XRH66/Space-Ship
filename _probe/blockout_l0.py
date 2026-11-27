"""L0 粗模：按 spec.py 的站位摆九大总成的占位体，出正交三视图。"""
import bpy, bmesh, math, json, os, sys
sys.path.insert(0, r'X:\General-Project\Space-Ship')
import spec

OUT = r"X:\General-Project\Space-Ship\renders\blockout"
os.makedirs(OUT, exist_ok=True)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)

def mat(name, v):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (v, v, v, 1)
    b.inputs["Roughness"].default_value = 0.65
    return m

def box(name, x0, x1, y0, y1, z0, z1, grey):
    me = bpy.data.meshes.new(name)
    vs = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
          (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    fs = [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    me.from_pydata(vs, [], fs)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat("M_" + name, grey))
    return ob

L, H = spec.L, spec.H
y = spec.y_of
X_BODY = spec.W_BODY / 2.0
X_MAX = spec.W_MAX / 2.0
Z_B, Z_T = spec.Z_BOTTOM, spec.Z_TOP

# ---- 九大总成占位（站位取自 spec.STATIONS，横向取比例） ----
box("FWD", -X_BODY*0.62, X_BODY*0.62, y(0.00), y(0.24), Z_B*0.55, Z_T*0.72, 0.62)
box("CPK", -X_BODY*0.34, X_BODY*0.34, y(0.02), y(0.17), Z_T*0.18, Z_T*0.80, 0.80)
box("SPD", -1.6, 1.6, y(0.10), y(0.78), Z_T*0.42, Z_T*0.88, 0.45)
box("MID", -X_BODY, X_BODY, y(0.24), y(0.69), Z_B*0.92, Z_T*0.42, 0.68)
box("POD", X_BODY*0.55, X_BODY*1.02, y(0.27), y(0.47), Z_B*0.35, Z_T*0.34, 0.74)
box("TRS", X_BODY*0.86, X_MAX, y(0.30), y(0.66), Z_B*0.55, Z_T*0.30, 0.52)
box("DUC", X_BODY*0.70, X_BODY*0.98, y(0.28), y(0.52), Z_B*0.80, Z_T*0.22, 0.58)
box("ENG", -X_BODY*0.92, X_BODY*0.92, y(0.69), y(0.95), Z_B, Z_T*0.55, 0.42)
box("AUX", -X_BODY*0.78, X_BODY*0.78, y(0.58), y(0.86), Z_B*1.18, Z_B*0.55, 0.50)

# ---- 镜像出另一侧（左舷）----
for name in ("POD", "TRS", "DUC"):
    src = bpy.data.objects[name]
    cp = src.copy()
    cp.data = src.data.copy()
    cp.name = name + "_L"
    bpy.context.collection.objects.link(cp)
    cp.scale.x = -1

# ---- 相机：三个正交 ----
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.film_transparent = False
scene.display.shading.light = "STUDIO"
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = "BOTH"
scene.world = bpy.data.worlds.new("W")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.64, 0.66, 1)

def add_cam(name, loc, rot, ortho_scale, res_x, res_y):
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO"
    cd.ortho_scale = ortho_scale
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    ob.rotation_euler = rot
    bpy.context.collection.objects.link(ob)
    return ob

# 侧视：从 -X 看向 +X；俯视：从 +Z 向下；正视：从 -Y 看向 +Y
cams = {
    "side":  add_cam("cam_side",  (-80, 0, 0), (math.radians(90), 0, math.radians(-90)), L*1.06, 1670, 476),
    "top":   add_cam("cam_top",   (0, 0, 80),  (0, 0, 0), (L*1.06), 1670, 640),
    "front": add_cam("cam_front", (0, -80, 0), (math.radians(90), 0, 0), (W_MAX_IF := spec.W_MAX)*1.2, 710, 490),
}
for k, cam in cams.items():
    scene.camera = cam
    scene.render.resolution_x = cam.data.ortho_scale and 0 or 0

res_map = {"side": (1670, 476), "top": (1670, 640), "front": (710, 490)}
out = {}
for k, cam in cams.items():
    scene.camera = cam
    rx, ry = res_map[k]
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    fp = os.path.join(OUT, "l0_" + k + ".png")
    scene.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    out[k] = fp
print("DSH_RESULT " + json.dumps({"shots": out, "objects": len(bpy.data.objects)}))