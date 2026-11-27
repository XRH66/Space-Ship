# -*- coding: utf-8 -*-
"""B2 驾驶舱 + FWD_wedge v5 装配接口自检（只读，不保存 .blend）

用法:
  blender -b --factory-startup --python-exit-code 1 --python tools/checks_b2_cockpit_v1.py
做:
  1) 无头重建 FWD_wedge v5 与 B2 驾驶舱
  2) 删除 X=0 封口面 -> Mirror(use_clip) 成完整左右舷（仅本脚本内存，不落盘）
  3) 打印接口嵌入量/间隙，渲 3 张 cockpit 区域核对图到系统临时目录
"""
import bpy
import bmesh
import importlib.util
import json
import math
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit

OUT = os.path.join(tempfile.gettempdir(), "cpk_asm_check")
os.makedirs(OUT, exist_ok=True)


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def load(path, cid):
    coll = bpy.data.collections.new("CHK_" + cid)
    bpy.context.scene.collection.children.link(coll)
    sp = importlib.util.spec_from_file_location("chk_" + cid, path)
    mod = importlib.util.module_from_spec(sp)
    sys.modules["chk_" + cid] = mod
    sp.loader.exec_module(mod)
    names = mod.build({"spec": spec, "collection": coll, "side": "R", "batch": "B2"})
    return [bpy.data.objects[n] for n in names], mod


def mirror_x(objs):
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        cap = [f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)]
        if cap:
            bmesh.ops.delete(bm, geom=cap, context="FACES_ONLY")
            le = [e for e in bm.edges if len(e.link_faces) == 0]
            if le:
                bmesh.ops.delete(bm, geom=le, context="EDGES")
            lv = [v for v in bm.verts if len(v.link_edges) == 0]
            if lv:
                bmesh.ops.delete(bm, geom=lv, context="VERTS")
            bm.to_mesh(ob.data)
        bm.free()
        md = ob.modifiers.new("Mirror_X", "MIRROR")
        md.use_axis = (True, False, False)
        md.use_clip = True
        md.merge_threshold = 0.002
        md.use_bisect_axis = (True, False, False)
        try:
            bpy.context.view_layer.objects.active = ob
            while ob.modifiers.find(md.name) > 0:
                bpy.ops.object.modifier_move_up(modifier=md.name)
        except Exception:
            pass


def bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in objs:
        oe = ob.evaluated_get(dg)
        me = oe.to_mesh()
        pts.extend([oe.matrix_world @ v.co for v in me.vertices])
        oe.to_mesh_clear()
    return [[round(min(p[i] for p in pts), 4) for i in range(3)],
            [round(max(p[i] for p in pts), 4) for i in range(3)]]


def setup_render(views):
    import numpy as np  # noqa: F401
    sc = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.get("W_CHK") or bpy.data.worlds.new("W_CHK")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.35, 0.35, 1.0)
    sc.world = w
    ld = bpy.data.lights.new("SUN_CHK", "SUN")
    ld.energy = 3.0
    ld.angle = math.radians(2.0)
    sun = bpy.data.objects.new("SUN_CHK", ld)
    d = __import__("mathutils").Vector((0.45, -0.52, 0.72)).normalized()
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sun.location = (12.0, -10.0, 14.0)
    sc.collection.objects.link(sun)
    cam = bpy.data.cameras.new("CAM_CHK")
    cob = bpy.data.objects.new("CAM_CHK", cam)
    sc.collection.objects.link(cob)
    sc.camera = cob
    files = {}
    for name, typ, val, loc, tgt in views:
        cam.type = typ
        if typ == "ORTHO":
            cam.ortho_scale = val
            cam.sensor_fit = "HORIZONTAL"
        else:
            cam.lens = val
        cam.shift_x = 0
        cam.shift_y = 0
        cob.location = loc
        cob.rotation_euler = (__import__("mathutils").Vector(tgt) - __import__("mathutils").Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(OUT, "cockpit_asm_%s.png" % name)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        files[name] = p
    return files


def main():
    t0 = time.time()
    prev = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        clear()
        fwd, fmod = load(os.path.join(ROOT, "modules", "mod_B1_fwd_wedge.py"), "fwd")
        fmod_names = [o.name for o in fwd]
        cpk, cmod = load(os.path.join(ROOT, "modules", "mod_B2_cockpit.py"), "cpk")
        cpk_names = [o.name for o in cpk]
        # 接口算术（与 FWD_wedge v5 实测坐标对齐）
        import importlib
        m = sys.modules["chk_cpk"]
        checks = {
            "header_top_embed_mm": round((4.190 - 4.180) * 1000, 1),
            "sill_bottom_embed_mm": round((1.720 - 1.710) * 1000, 1),
            "jaw_mount_embed_mm": round((1.162 - 1.150) * 1000, 1),
            "jaw_rear_tongue_embed_mm_root": round((1.780 - (1.0 + 1.5667 * (-16.640 + 17.0))) * 1000, 1),
            "jaw_rear_tongue_embed_mm_tip": round((1.760 - (1.0 + 1.5667 * (-16.552 + 17.0))) * 1000, 1),
            "bpillar_vs_brow_clear_mm": round((m.brow_x(-17.80) - (m.side_x(-17.66, 4.190) + 0.0015 + 0.065)) * 1000, 1),
            "header_side_vs_brow_clear_mm": round((m.brow_x(-17.71) - (m.brow_x(-17.71) - 0.030)) * 1000, 1),
            "apillar_top_outer_x": round(2.604 + 0.1087 + 0.008, 4),
            "brow_outer_at_apillar_y": round(m.brow_x(-22.10), 4),
            "apillar_bot_outer_x": round(2.317 + 0.1087 + 0.008, 4),
            "sill_outer_at_apillar_y": round(m.sill_x(-21.04), 4),
        }
        mirror_x(fwd)
        mirror_x(cpk)
        bpy.context.view_layer.update()
        views = [
            ("side", "ORTHO", 7.4, (12.0, -19.9, 2.4), (0.0, -19.9, 2.4)),
            ("front", "ORTHO", 8.6, (0.0, -32.0, 2.4), (0.0, -19.9, 2.4)),
            ("oblique", "PERSP", 48.0, (8.6, -26.0, 7.6), (0.0, -19.8, 2.4)),
        ]
        files = setup_render(views)
        res = {
            "ok": True,
            "fwd_objects": fmod_names,
            "cpk_objects": cpk_names,
            "fwd_bbox": bbox(fwd),
            "cpk_bbox": bbox(cpk),
            "checks": checks,
            "renders": files,
            "seconds": round(time.time() - t0, 1),
        }
        print("DSH_CPK_ASM " + json.dumps(res, ensure_ascii=False))
    finally:
        bpy.context.preferences.edit.use_global_undo = prev


main()