# -*- coding: utf-8 -*-
"""tools/checks_B2_cockpit_v2.py —— B2 驾驶舱 v2 装配态质检（FWD_wedge v5 + CPK v2）

用法: blender -b --factory-startup --python-exit-code 1 --python tools/checks_B2_cockpit_v2.py
做: 同一场景合建 B1 楔形 + B2 驾驶舱 10 件 -> 接触探针 + 喷口/玻璃穿插检查
    -> 5 张装配态 QC 图 renders/sample/cockpit_v2_qc_<view>.png -> 打印 DSH_QC json
"""
import os
import sys
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
import modules.mod_B1_fwd_wedge as W
import modules.mod_B2_cockpit as C

OUT = os.path.join(ROOT, "renders", "sample")
SAMPLES = 32


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def build_module(mod, tag):
    col = bpy.data.collections.new(tag)
    bpy.context.scene.collection.children.link(col)
    ctx = {"spec": spec, "collection": col, "side": "R", "batch": tag}
    return mod.build(ctx)


def bvh_of(ob, dg):
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=obe.matrix_world, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    obe.to_mesh_clear()
    return tree


def main():
    clear()
    w_names = build_module(W, "FWD")
    c_names = build_module(C, "CPK")
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene

    probes = [
        ("light_flange_a", (1.268, -19.772, 4.800), (0, 0, -1), 0.20),
        ("light_flange_b", (1.832, -18.928, 4.800), (0, 0, -1), 0.20),
        ("rail_post_1", (C.rail_x(-22.10), -22.10, 4.800), (0, 0, -1), 0.20),
        ("rail_post_4", (C.rail_x(-18.00), -18.00, 4.800), (0, 0, -1), 0.20),
        ("corner_lamp", (2.520, -22.300, 4.784), (0, 0, -1), 0.20),
        ("bumper_lip", (1.000, -22.550, 4.745), (0, 1, 0), 0.30),
        ("tool_H1_pad", (3.900, -16.950, 3.300), (-0.903, 0.430, 0.0), 0.30),
        ("tool_H2_lug", (4.600, -15.530, 3.480), (-0.903, 0.430, 0.0), 0.30),
        ("tool_H3_hanger", (4.670, -13.550, 4.050), (0, 0, 1), 0.30),
        ("shoulder_box", (3.700, -14.950, 5.050), (0, 0, -1), 0.20),
        ("rcs_chassis", (3.700, -17.440, 3.450), (-0.903, 0.430, 0.0), 0.30),
        ("sill_handle", (3.128, -18.100, 1.440), (-0.976, 0.217, 0.0), 0.20),
        ("pod_top", (1.000, -19.000, 1.130), (0, 0, 1), 0.20),
        ("pod_rear_web", (0.500, -17.550, 0.500), (0, 1, 0), 0.30),
    ]
    contact = []
    for tag, o, d, dist in probes:
        hit, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector(o), Vector(d).normalized(), distance=dist)
        contact.append({
            "tag": tag,
            "hit": None if not hit else ob.name,
            "dist": None if not hit else round(dist - (loc - Vector(o)).length, 4),
            "depth": None if not hit else round((loc - Vector(o)).length, 4),
            "at": None if not hit else [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
        })

    # 新件与护杠 / 玻璃不得穿插
    fam_new = ["CPK_roof_lights_01", "CPK_roof_rails_01", "CPK_ext_tools_01", "FWD_sensor_01"]
    inter = {}
    for a in fam_new:
        ta = bvh_of(bpy.data.objects[a], dg)
        for b in ("FWD_jaw_01", "CPK_glass_01", "FWD_bow_wedge_01", "FWD_shoulder_front_01",
                  "FWD_core_fwd_01", "CPK_frame_01"):
            tb = bvh_of(bpy.data.objects[b], dg)
            inter["%s|%s" % (a, b)] = len(ta.overlap(tb))

    # ---- 渲染
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.get("W_QC") or bpy.data.worlds.new("W_QC")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.35, 0.35, 1.0)
    scene.world = w
    ld = bpy.data.lights.new("SUN", "SUN")
    ld.energy = 3.0
    ld.angle = math.radians(2.0)
    sun = bpy.data.objects.new("SUN", ld)
    d = Vector((0.45, -0.52, 0.72)).normalized()
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sun.location = (12.0, -10.0, 14.0)
    scene.collection.objects.link(sun)
    cam = bpy.data.cameras.new("CAM")
    cob = bpy.data.objects.new("CAM", cam)
    scene.collection.objects.link(cob)
    scene.camera = cob

    views = {
        "oblique": dict(loc=(11.6, -28.6, 8.4), tgt=(1.30, -19.60, 2.40), lens=52.0),
        "side": dict(loc=(13.0, -19.60, 2.85), tgt=(0.0, -19.60, 2.85), lens=0.0, ortho=7.2),
        "front": dict(loc=(1.20, -31.0, 2.85), tgt=(1.20, -19.60, 2.85), lens=0.0, ortho=7.0),
        "close_roof": dict(loc=(8.6, -26.0, 8.4), tgt=(1.85, -19.70, 5.00), lens=85.0),
        "close_chin": dict(loc=(8.4, -25.2, 1.20), tgt=(1.05, -19.40, 0.55), lens=85.0),
        "close_aft": dict(loc=(9.8, -18.6, 7.9), tgt=(4.10, -14.30, 4.60), lens=72.0),
    }
    files = {}
    for name, v in views.items():
        if v.get("ortho"):
            cam.type = "ORTHO"
            cam.ortho_scale = v["ortho"]
            cam.sensor_fit = "VERTICAL"
        else:
            cam.type = "PERSP"
            cam.lens = v["lens"]
        cob.location = v["loc"]
        cob.rotation_euler = (Vector(v["tgt"]) - Vector(v["loc"])).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(OUT, "cockpit_v2_qc_%s.png" % name)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        files[name] = path

    res = {"ok": True, "wedge": len(w_names), "cockpit": len(c_names), "contact": contact,
           "intersections": inter, "files": files}
    print("DSH_QC " + json.dumps(res, ensure_ascii=False))


main()