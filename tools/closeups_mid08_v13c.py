import bpy, math, os, sys
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13c.blend"))
sc = bpy.context.scene
cam = bpy.data.objects.get("CAMS_QC")
if cam is None:
    cd = bpy.data.cameras.new("CAMS_QC")
    cam = bpy.data.objects.new("CAMS_QC", cd)
    sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "PERSP"
cam.data.lens = 70.0
sc.render.resolution_x = 900
sc.render.resolution_y = 700
shots = [("raise", (8.45, -3.05, 2.78), (0.95, -1.10, 0.75), 2.6),
         ("capdec", (8.55, 8.75, -1.15), (0.80, -0.95, -0.42), 2.8),
         ("tri", (8.52, 2.68, -1.95), (1.00, -0.62, 0.30), 1.8),
         ("ring", (8.60, 5.60, 0.16), (1.00, -0.85, 0.55), 1.5)]
for name, target, offset, dist in shots:
    t = Vector(target)
    cam.location = t + Vector(offset).normalized() * dist
    d = (t - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "renders/sample/mid08_v13c_close_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
