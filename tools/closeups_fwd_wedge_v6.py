# -*- coding: utf-8 -*-
"""B1 FWD_wedge v6 L3 细节特写（无头，复用 run_module 已存样件的灯光与 Cycles 设置）。"""
import bpy, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "renders", "sample")

scene = bpy.context.scene
cam = bpy.data.objects.get("CAM")
if cam is None:
    cd = bpy.data.cameras.new("CAM"); cam = bpy.data.objects.new("CAM", cd)
    scene.collection.objects.link(cam)
scene.camera = cam


def shot(tag, loc, target, lens=58.0, samples=32, res=(1600, 900)):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_fit = "HORIZONTAL"
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.cycles.samples = samples
    scene.render.filepath = os.path.join(OUT, "fwd_wedge_v6_cu_%s.png" % tag)
    bpy.ops.render.render(write_still=True)
    print("CU", tag, scene.render.filepath)


shot("deck", (11.8, 0.8, 9.2), (6.05, 3.6, 4.90), 62.0)
shot("bow", (5.6, -24.6, 7.9), (1.25, -19.7, 4.78), 55.0)
shot("cheek", (12.8, -9.9, 5.7), (6.85, -7.1, 4.15), 58.0)
shot("seam", (10.4, -8.8, 7.6), (6.35, -4.55, 4.88), 62.0)
shot("under", (10.2, -7.4, 2.2), (5.9, -4.8, 3.75), 55.0)