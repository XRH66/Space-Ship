# -*- coding: utf-8 -*-
"""FWD_wedge v5 镜像后拓扑门禁（只做内存合龙，不读写 .blend）

复刻 tools/build_ship.py 的 apply_mirror_x(centerline=True)：
  1. 剔除 X=0 对称面封口面与孤立边；
  2. 挂 Mirror_X（use_clip + merge 2 mm + bisect），并移到 BEVEL 之前；
  3. 用求值网格统计 nonmanifold / degenerate，确认单侧与镜像后均为 0。
"""
import os
import sys
import json
import importlib.util

import bpy
import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for d in list(block):
            if d.users == 0:
                block.remove(d)


def apply_mirror_x(ob, centerline=True):
    if ob.type != "MESH":
        return
    if any(m.type == "MIRROR" for m in ob.modifiers):
        return
    if centerline:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        cap_faces = [f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)]
        if cap_faces:
            bmesh.ops.delete(bm, geom=cap_faces, context="FACES_ONLY")
            loose_edges = [e for e in bm.edges if len(e.link_faces) == 0]
            if loose_edges:
                bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
            loose_verts = [v for v in bm.verts if len(v.link_edges) == 0]
            if loose_verts:
                bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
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


def stats(ob, dg):
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg_n = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    xs = [v.co.x for v in bm.verts]
    out = dict(name=ob.name, tris=tri, nonmanifold=nm, degenerate=dg_n,
               min_x=round(min(xs), 6) if xs else None, max_x=round(max(xs), 6) if xs else None)
    bm.free()
    obe.to_mesh_clear()
    return out


def main():
    clear_scene()
    coll = bpy.data.collections.new("COL_FWD_MIRROR_CHECK")
    bpy.context.scene.collection.children.link(coll)
    mod_path = os.path.join(ROOT, "modules", "mod_B1_fwd_wedge.py")
    sp = importlib.util.spec_from_file_location("mod_fwd_mirror_check", mod_path)
    mod = importlib.util.module_from_spec(sp)
    sys.modules["mod_fwd_mirror_check"] = mod
    sp.loader.exec_module(mod)
    names = mod.build({"spec": spec, "collection": coll, "side": "R", "batch": "B1"})
    bpy.context.view_layer.update()
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    for ob in objs:
        apply_mirror_x(ob, centerline=True)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    per = [stats(ob, dg) for ob in objs]
    tot_tri = sum(p["tris"] for p in per)
    tot_nm = sum(p["nonmanifold"] for p in per)
    tot_dg = sum(p["degenerate"] for p in per)
    print("DSH_MIRROR_AUDIT " + json.dumps({
        "objects": len(per),
        "triangles": tot_tri,
        "nonmanifold": tot_nm,
        "degenerate": tot_dg,
        "min_x": min(p["min_x"] for p in per),
        "max_x": max(p["max_x"] for p in per),
        "per_object": per,
    }, ensure_ascii=False))


main()
