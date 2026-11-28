import bpy, math, os
from mathutils import Vector
ROOT = r"X:\General-Project\Space-Ship"
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "build", "samples", "ldg_fwd_v1.blend"))
scene = bpy.context.scene
scene.cycles.samples = 96
scene.cycles.use_denoising = True
w = scene.world
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.42, 0.44, 1.0)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
sun = bpy.data.objects.get("SUN")
sun.data.energy = 5.0
sun.data.angle = math.radians(3.0)
cam = bpy.data.objects["CAM"]
cam.data.lens = 45.0
cam.data.type = "PERSP"

def look(loc, target):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

shots = [
    ("front", (6.8, -25.0, -0.6), (0.9, -17.2, -4.55)),
    ("side", (8.2, -12.6, -1.6), (1.2, -13.4, -4.7)),
    ("guard", (4.8, -23.2, -3.2), (1.1, -18.2, -4.9)),
]
for name, loc, tgt in shots:
    look(loc, tgt)
    scene.render.filepath = os.path.join(ROOT, "build", "tmp", "ldg_qa_" + name + ".png")
    bpy.ops.render.render(write_still=True)
print("DSH_QA_OK")
