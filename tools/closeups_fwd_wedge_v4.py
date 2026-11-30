# -*- coding: utf-8 -*-
"""FWD_wedge v4 顶甲三级缝隙近景检查（舰首 5 槽 / 肩后 U 轨与传感盒 / deck_mid 压筋）。"""
import bpy, math, os, sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PATH = resolve_asset(ARGV[0] if ARGV else "build/samples/fwd_wedge_v4.blend")
bpy.ops.wm.open_mainfile(filepath=PATH)
scene = bpy.context.scene
scene.render.resolution_x = 1400
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.cycles.samples = 48
scene.render.image_settings.file_format = "PNG"

cob = bpy.data.objects.get("CAM")
if cob is None:
    cam = bpy.data.cameras.new("CAM")
    cob = bpy.data.objects.new("CAM", cam)
    bpy.context.collection.objects.link(cob)
    scene.camera = cob
cam = cob.data
cam.type = "PERSP"
cam.sensor_fit = "HORIZONTAL"
cam.shift_x = 0.0
cam.shift_y = 0.0


def shot(name, loc, target, lens=70.0):
    cam.lens = lens
    cob.location = Vector(loc)
    d = (Vector(target) - Vector(loc))
    cob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(ROOT, "renders", "sample", "fwd_wedge_v4_cu_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("SHOT " + name + " -> " + scene.render.filepath)


shot("bow_vent", (5.10, -13.90, 8.60), (2.30, -17.30, 4.86), 72.0)
shot("aft_rail", (7.90, -3.00, 7.60), (4.55, -6.80, 4.83), 55.0)
shot("deck_ribs", (6.90, -3.40, 7.10), (3.85, -0.60, 4.63), 52.0)
