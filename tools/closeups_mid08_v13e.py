import bpy, os, sys
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13e.blend"))
sc = bpy.context.scene
cam = bpy.data.objects.get("CAMS_QC")
if cam is None:
    cd = bpy.data.cameras.new("CAMS_QC"); cam = bpy.data.objects.new("CAMS_QC", cd); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "PERSP"; cam.data.lens = 65.0
sc.render.resolution_x = 900; sc.render.resolution_y = 700
shots = [("neck", (8.30, 8.05, -0.2), (1.0, -1.0, -0.15), 3.2),
         ("neck30", (8.25, 8.05, -0.2), (1.0, -1.0, -0.85), 3.2),
         ("num", (8.70, 4.55, -0.65), (1.0, -0.35, 0.18), 1.6),
         ("win", (8.60, 5.40, 2.95), (0.9, -0.5, 0.7), 1.5),
         ("d9", (8.30, -2.05, -2.70), (1.0, -0.45, 0.5), 1.9)]
for name, t, off, dist in shots:
    tv = Vector(t)
    cam.location = tv + Vector(off).normalized() * dist
    cam.rotation_euler = (tv - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "renders/sample/mid08_v13e_close_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
