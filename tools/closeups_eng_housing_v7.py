# -*- coding: utf-8 -*-
"""ENG_housing v7 rear nozzle close-ups + objective cavity raycast checks.

Run:
  blender -b --factory-startup --python tools/closeups_eng_housing_v7.py
"""
import bpy
import json
import math
import os
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
BLEND = resolve_asset("build/samples/eng_housing_v7.blend")
OUT = os.path.join(ROOT, "renders", "sample")


def look_at(ob, loc, target):
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_sun(name, src, energy, angle=4.0):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.angle = math.radians(angle)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    src = Vector(src).normalized()
    ob.rotation_euler = (-src).to_track_quat("-Z", "Y").to_euler()
    ob.location = src * 30.0
    return ob


def hit_ray(scene, dg, origin, direction):
    hit, loc, nor, idx, ob, mat = scene.ray_cast(dg, Vector(origin), Vector(direction), distance=40.0)
    if not hit or ob is None:
        return {"hit": False}
    mi = None
    name = None
    if ob.data and idx is not None and idx < len(ob.data.polygons):
        mi = ob.data.polygons[idx].material_index
        if mi < len(ob.data.materials) and ob.data.materials[mi]:
            name = ob.data.materials[mi].name
    return {"hit": True, "object": ob.name, "y": round(float(loc.y), 4),
            "point": [round(float(v), 4) for v in loc],
            "normal": [round(float(v), 4) for v in nor],
            "material": name}


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    w = bpy.data.worlds.get("W_RIG")
    if w and w.use_nodes:
        bg = w.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.32, 0.32, 0.32, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    # 尾视专属布光：后上主光 + 后左补光 + 前上轮廓光（保留深腔层次）
    add_sun("SUN_REAR_KEY", (0.35, 0.85, 0.55), 3.0)
    add_sun("SUN_REAR_FILL", (-0.65, 0.55, 0.15), 1.3)
    add_sun("SUN_FRONT_RIM", (0.10, -0.45, 0.95), 1.6)
    cam = bpy.data.objects.get("CAM")
    scene.camera = cam
    shots = []

    def shot(name, loc, target, lens=50.0, ortho=None, size=(1400, 1000), vertical=False):
        scene.render.resolution_x, scene.render.resolution_y = size
        if ortho is None:
            cam.data.type = "PERSP"
            cam.data.lens = lens
        else:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = ortho
        cam.data.sensor_fit = "VERTICAL" if vertical else "HORIZONTAL"
        look_at(cam, loc, target)
        path = os.path.join(OUT, "eng_housing_v7_cu_%s.png" % name)
        scene.render.filepath = path
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        shots.append({"name": "cu_" + name, "path": path})

    # 正后视：三喷口同框，检查是否仍有实心平板
    shot("rear", (6.23, 32.0, 0.80), (6.23, 21.4, 0.80),
         ortho=11.8, size=(1000, 1500), vertical=True)
    # 右后上斜视：矢量瓣 / 磁约束环 / EM 核层次
    shot("rear_oblique", (18.0, 33.0, 10.0), (6.9, 20.8, 0.8), lens=35.0)
    # 上喷口近景
    shot("upper", (10.6, 27.3, 8.6), (4.90, 21.8, 4.55), lens=55.0)
    # 下钟形喷口近景（从后下往上看）
    shot("lower", (10.6, 27.0, -7.4), (4.75, 19.9, -3.10), lens=50.0)
    # 尾箍 2D 矢量口近景
    shot("aft", (15.0, 29.0, 0.0), (7.50, 21.9, 0.0), lens=40.0)

    # ---- 客观检查：三喷口正后射线不得在尾面附近被平板挡住
    dg = bpy.context.evaluated_depsgraph_get()
    rays = {
        "upper_core": ((4.8907, 28.0, 4.5325), (0.0, -1.0, 0.0)),
        "lower_core": ((4.6500, 28.0, -3.1000), (0.0, -1.0, 0.0)),
        "aft_core": ((7.5000, 28.0, -0.1000), (0.0, -1.0, 0.0)),
        "upper_petal_ring": ((4.8907 + 0.92, 28.0, 4.5325), (0.0, -1.0, 0.0)),
    }
    hits = {k: hit_ray(scene, dg, o, d) for k, (o, d) in rays.items()}
    em = {}
    for nm in ("ENG_upper_nozzle_01", "ENG_lower_nozzle_01", "ENG_aft_nozzle_01"):
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        cnt = 0
        for p in me.polygons:
            mi = p.material_index
            if mi < len(me.materials) and me.materials[mi] and me.materials[mi].name == "M_Emissive_Core":
                cnt += 1
        if cnt:
            em[nm] = cnt
        obe.to_mesh_clear()
    bb = [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]]
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith("ENG_"):
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        for v in me.vertices:
            p = obe.matrix_world @ v.co
            for i in range(3):
                bb[0][i] = min(bb[0][i], p[i])
                bb[1][i] = max(bb[1][i], p[i])
        obe.to_mesh_clear()
    print("DSH_CLOSEUPS " + json.dumps({
        "ok": True,
        "shots": shots,
        "rays": hits,
        "em_faces": em,
        "bbox": [[round(v, 4) for v in bb[0]], [round(v, 4) for v in bb[1]]],
    }, ensure_ascii=False))


main()