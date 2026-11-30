import bpy, os, sys
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
bpy.ops.wm.open_mainfile(filepath=resolve_asset("build/samples/mid08_v13d.blend"))
sc = bpy.context.scene
cam = bpy.data.objects.get("CAMS_QC")
if cam is None:
    cd = bpy.data.cameras.new("CAMS_QC"); cam = bpy.data.objects.new("CAMS_QC", cd); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "PERSP"; cam.data.lens = 62.0
sc.render.resolution_x = 900; sc.render.resolution_y = 700
shots = [("neckside", (8.35, 8.15, -0.6), (1.0, -1.0, -0.45), 3.4),
         ("captop", (8.30, 9.55, 1.4), (0.9, -0.6, 1.0), 3.0),
         ("d9", (8.30, -2.10, -2.70), (1.0, -0.5, 0.55), 2.0),
         ("back", (8.20, 7.20, -2.60), (0.85, -0.75, -0.55), 3.0)]
for name, t, off, dist in shots:
    tv = Vector(t)
    cam.location = tv + Vector(off).normalized() * dist
    cam.rotation_euler = (tv - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "renders/sample/mid08_v13d_close_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
