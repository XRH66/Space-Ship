import bpy, math, os, sys
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13.blend"))
sc = bpy.context.scene
cam = bpy.data.objects.get("CAMS_QC")
if cam is None:
    cd = bpy.data.cameras.new("CAMS_QC")
    cam = bpy.data.objects.new("CAMS_QC", cd)
    sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "PERSP"
cam.data.lens = 65.0
sc.render.resolution_x = 900
sc.render.resolution_y = 700
sc.render.film_transparent = False
shots = [("door", (8.45, 5.5, 2.1), (0.55, -0.75, 0.35)),
         ("recess", (8.40, -2.10, -2.55), (0.60, -0.55, 0.35)),
         ("chamfer", (8.45, 2.72, -1.98), (0.55, -0.55, 0.42))]
for name, target, offset in shots:
    t = Vector(target)
    cam.location = t + Vector(offset).normalized() * 3.2
    d = (t - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "renders/sample/mid08_v13_close_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, sc.render.filepath)
print("DONE")
