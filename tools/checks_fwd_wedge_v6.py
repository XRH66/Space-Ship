# -*- coding: utf-8 -*-
"""B1 FWD_wedge v6 自检：9 冻结对象零漂移 + 拓扑诊断 + 新增件 keepout。

用法（无头）：
  blender -b --factory-startup --python-exit-code 1 --python tools/checks_fwd_wedge_v6.py
输出一行：DSH_CHECK {json}
"""
import bpy
import bmesh
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit

FROZEN = [
    "FWD_core_fwd_01", "FWD_core_mid_01", "FWD_bow_wedge_01",
    "FWD_shoulder_front_01", "FWD_shoulder_aft_01", "FWD_deck_mid_01",
    "FWD_seam_baffle_01", "FWD_waist_truss_01", "FWD_bow_hardware_01",
]
NEW_OBJECTS = ["FWD_armor_plates_01", "FWD_shoulder_trim_01", "FWD_bolts_01"]

# 与 B2/B5/MID08 的硬避让盒（世界坐标）
KEEPOUT = {
    "B2_roof_light": ([1.05, -20.00, 4.70], [2.05, -18.70, 5.60]),
    "B2_roof_rail": ([2.85, -22.40, 4.70], [3.40, -17.85, 5.15]),
    "B2_cockpit_vol": ([0.00, -22.60, 1.00], [4.60, -15.45, 4.16]),
    "B2_shoulder_sensor": ([3.62, -15.05, 4.95], [4.35, -13.67, 5.16]),
    "B5_pod_mount": ([4.25, -15.85, 2.20], [5.75, -10.40, 3.16]),
    "MID08_lower": ([7.095, -4.25, -3.40], [9.00, 10.30, 4.23]),
}


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for d in list(block):
            if d.users == 0:
                block.remove(d)


def load_build(path, name):
    clear_scene()
    kit.ensure_mats()
    coll = bpy.data.collections.new("COL_" + name)
    bpy.context.scene.collection.children.link(coll)
    ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B1"}
    sm = importlib.util.spec_from_file_location("mod_" + name, path)
    mod = importlib.util.module_from_spec(sm)
    sys.modules["mod_" + name] = mod
    sm.loader.exec_module(mod)
    mod.build(ctx)
    bpy.context.view_layer.update()


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    return obe, obe.to_mesh()


def obj_sig(name):
    ob = bpy.data.objects[name]
    obe, me = evaluated(ob)
    h = hashlib.md5()
    for v in me.vertices:
        h.update(("%.6f,%.6f,%.6f;" % (v.co.x, v.co.y, v.co.z)).encode("ascii"))
    for p in me.polygons:
        h.update(("%s|%d;" % (",".join(str(i) for i in p.vertices), p.material_index)).encode("ascii"))
    bb = [[min(v.co[i] for v in me.vertices) for i in range(3)],
          [max(v.co[i] for v in me.vertices) for i in range(3)]]
    sig = {"md5": h.hexdigest(), "verts": len(me.vertices), "faces": len(me.polygons),
           "bbox": [[round(x, 6) for x in bb[0]], [round(x, 6) for x in bb[1]]]}
    obe.to_mesh_clear()
    return sig


def topology(name):
    ob = bpy.data.objects[name]
    obe, me = evaluated(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = [e for e in bm.edges if len(e.link_faces) != 2]
    dg = [f for f in bm.faces if f.calc_area() < 1e-6]
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    det = []
    for e in nm[:12]:
        m = (e.verts[0].co + e.verts[1].co) * 0.5
        det.append([round(m.x, 4), round(m.y, 4), round(m.z, 4), len(e.link_faces)])
    bm.free()
    obe.to_mesh_clear()
    return {"tris": tris, "nonmanifold": len(nm), "degenerate": len(dg), "nm_edges": det}


def coord_set(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return set()
    obe, me = evaluated(ob)
    s = set()
    for v in me.vertices:
        s.add((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)))
    obe.to_mesh_clear()
    return s


def keepout_hits(base_sets):
    """只检查 v6 相对 pre-v6 新增的顶点，避免把既有紧固件误报。"""
    hits = {}
    for nm in NEW_OBJECTS:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        obe, me = evaluated(ob)
        old = base_sets.get(nm, set())
        for v in me.vertices:
            p = v.co
            if (round(p.x, 4), round(p.y, 4), round(p.z, 4)) in old:
                continue
            for k, (lo, hi) in KEEPOUT.items():
                if all(lo[i] - 1e-6 <= p[i] <= hi[i] + 1e-6 for i in range(3)):
                    hits.setdefault(k, []).append([nm, round(p.x, 3), round(p.y, 3), round(p.z, 3)])
        obe.to_mesh_clear()
    return {k: {"count": len(v), "sample": v[:6]} for k, v in hits.items()}


def main():
    out = {"ok": True}
    # ---- 1 基线 v5（冻结快照）
    load_build(os.path.join(ROOT, "build", "tmp", "mod_B1_fwd_wedge_pre_v6.py"), "v5base")
    base = {n: obj_sig(n) for n in FROZEN}
    base_sets = {n: coord_set(n) for n in NEW_OBJECTS}
    # ---- 2 当前 v6
    load_build(os.path.join(ROOT, "modules", "mod_B1_fwd_wedge.py"), "v6")
    now = {n: obj_sig(n) for n in FROZEN}
    drift = {}
    for n in FROZEN:
        if base[n]["md5"] != now[n]["md5"]:
            drift[n] = {"v5": base[n], "v6": now[n]}
    out["frozen_drift"] = drift
    out["frozen_zero_drift"] = not drift
    out["topology"] = {n: topology(n) for n in NEW_OBJECTS + ["FWD_shoulder_aft_01", "FWD_deck_mid_01"]}
    out["keepout_hits"] = keepout_hits(base_sets)
    names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    out["objects"] = len(names)
    out["triangles"] = sum(topology(n)["tris"] for n in names)
    print("DSH_CHECK " + json.dumps(out, ensure_ascii=False))


main()