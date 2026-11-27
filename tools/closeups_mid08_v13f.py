import bpy, os
from mathutils import Vector
ROOT = r"X:\General-Project\Space-Ship"
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "build/samples/mid08_v13f.blend"))
sc = bpy.context.scene
cam = bpy.data.objects.get("CAMS_QC")
if cam is None:
    cd = bpy.data.cameras.new("CAMS_QC"); cam = bpy.data.objects.new("CAMS_QC", cd); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "PERSP"; cam.data.lens = 62.0
sc.render.resolution_x = 900; sc.render.resolution_y = 700
tv = Vector((8.25, 8.05, -0.2))
cam.location = tv + Vector((1.0, -1.0, -0.85)).normalized() * 3.0
cam.rotation_euler = (tv - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = os.path.join(ROOT, "renders/sample/mid08_v13f_close_neck30.png")
bpy.ops.render.render(write_still=True)
print("DONE")
