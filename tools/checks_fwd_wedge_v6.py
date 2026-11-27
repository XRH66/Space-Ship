# -*- coding: utf-8 -*-
"""B1 FWD_wedge v6 交付门禁：9 冻结对象零漂移 + 拓扑 + 材质 + 新增件 keepout。

用法（无头）：
  blender -b --factory-startup --python-exit-code 1 --python tools/checks_fwd_wedge_v6.py
输出一行：DSH_CHECK {json}

冻结签名取自 v6 改造前的同一模块（11 对象 / 8,678 tris）求值网格 md5；
任何冻结对象轮廓、坐标或材质槽变化都会使 md5 不一致并判失败。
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

FROZEN = {
    "FWD_core_fwd_01": {"md5": "19574f7c64c8e4e1fed39e844559009a", "verts": 13, "faces": 12},
    "FWD_core_mid_01": {"md5": "213db3f50f6ffe68df45690e0c31f3e4", "verts": 14, "faces": 11},
    "FWD_bow_wedge_01": {"md5": "99e18bf0faa3565d18ceb6a2e7f26851", "verts": 170, "faces": 161},
    "FWD_shoulder_front_01": {"md5": "71273d80287ff2a186bd6d90c7148f58", "verts": 135, "faces": 149},
    "FWD_shoulder_aft_01": {"md5": "8885d52279005f89d4e0a371eefa939f", "verts": 189, "faces": 202},
    "FWD_deck_mid_01": {"md5": "beb05ad47fa6ec7c42f4c3f771aa7328", "verts": 170, "faces": 180},
    "FWD_seam_baffle_01": {"md5": "dbef52d0de01168097bfe4a812c71f03", "verts": 24, "faces": 24},
    "FWD_waist_truss_01": {"md5": "73ce0924f4186cb5c3974f6b13eb3e6d", "verts": 2904, "faces": 2822},
    "FWD_bow_hardware_01": {"md5": "a03e6421f920f5e4b4bd9c0ea52ef4b6", "verts": 304, "faces": 226},
}
NEW_OBJECTS = ["FWD_armor_plates_01", "FWD_shoulder_trim_01", "FWD_bolts_01"]

# 与 B2 / B5 / MID08 的硬避让盒（世界坐标；均不含既有 v5 几何）
KEEPOUT = {
    "B2_roof_light": ([1.05, -20.00, 4.70], [2.05, -18.70, 5.60]),
    "B2_roof_rail": ([2.85, -22.40, 4.70], [3.40, -17.85, 5.15]),
    "B2_shoulder_sensor": ([3.62, -15.05, 4.95], [4.35, -13.67, 5.16]),
    "B5_waist_block": ([4.28, -9.65, -2.95], [6.80, -4.55, 1.86]),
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


def build_current():
    clear_scene()
    kit.ensure_mats()
    coll = bpy.data.collections.new("COL_v6")
    bpy.context.scene.collection.children.link(coll)
    path = os.path.join(ROOT, "modules", "mod_B1_fwd_wedge.py")
    sm = importlib.util.spec_from_file_location("mod_fwd_wedge_v6", path)
    mod = importlib.util.module_from_spec(sm)
    sys.modules["mod_fwd_wedge_v6"] = mod
    sm.loader.exec_module(mod)
    ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B1"}
    mod.build(ctx)
    bpy.context.view_layer.update()


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    return obe, obe.to_mesh()


def obj_sig(ob):
    obe, me = evaluated(ob)
    h = hashlib.md5()
    for v in me.vertices:
        h.update(("%.6f,%.6f,%.6f;" % (v.co.x, v.co.y, v.co.z)).encode("ascii"))
    for p in me.polygons:
        h.update(("%s|%d;" % (",".join(str(i) for i in p.vertices), p.material_index)).encode("ascii"))
    sig = {"md5": h.hexdigest(), "verts": len(me.vertices), "faces": len(me.polygons)}
    obe.to_mesh_clear()
    return sig


def main():
    out = {"ok": True}
    build_current()
    names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    out["objects"] = len(names)
    out["object_names"] = sorted(names)

    # ---- 1 冻结对象零漂移
    drift = {}
    for nm, ref in FROZEN.items():
        ob = bpy.data.objects.get(nm)
        if ob is None:
            drift[nm] = "missing"
            continue
        sig = obj_sig(ob)
        if sig != ref:
            drift[nm] = {"expect": ref, "actual": sig}
    out["frozen_drift"] = drift
    out["frozen_zero_drift"] = not drift

    # ---- 2 拓扑 / 材质 / 三角面
    tot_tris = 0
    tot_nm = 0
    tot_dg = 0
    bad_slots = []
    per = {}
    min_x = 1e9
    for nm in names:
        ob = bpy.data.objects[nm]
        obe, me = evaluated(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        nmc = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        dgc = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
        if not slots or any(f.material_index >= len(slots) for f in bm.faces):
            bad_slots.append(nm)
        min_x = min(min_x, min(v.co.x for v in me.vertices))
        per[nm] = {"tris": tri, "nonmanifold": nmc, "degenerate": dgc, "slots": slots}
        tot_tris += tri
        tot_nm += nmc
        tot_dg += dgc
        bm.free()
        obe.to_mesh_clear()
    out.update({"triangles": tot_tris, "nonmanifold": tot_nm, "degenerate": tot_dg,
                "bad_material_slots": bad_slots, "min_x": round(min_x, 6), "per_object": per})

    # ---- 3 新增件 keepout（全部 Mesh 顶点）
    hits = {}
    for nm in NEW_OBJECTS:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        obe, me = evaluated(ob)
        for v in me.vertices:
            p = v.co
            for k, (lo, hi) in KEEPOUT.items():
                if all(lo[i] - 1e-6 <= p[i] <= hi[i] + 1e-6 for i in range(3)):
                    hits.setdefault(k, []).append([nm, round(p.x, 3), round(p.y, 3), round(p.z, 3)])
        obe.to_mesh_clear()
    out["keepout_hits"] = {k: {"count": len(v), "sample": v[:4]} for k, v in hits.items()}

    # ---- 4 门禁汇总
    out["gate"] = {
        "nonmanifold_zero": tot_nm == 0,
        "degenerate_zero": tot_dg == 0,
        "tris_le_22000": tot_tris <= 22000,
        "tris_ge_14000": tot_tris >= 14000,
        "slots_ok": not bad_slots,
        "min_x_zero": abs(min_x) < 1e-6,
        "no_keepout_hits": not hits,
        "frozen_zero_drift": not drift,
    }
    out["pass"] = all(out["gate"].values())
    print("DSH_CHECK " + json.dumps(out, ensure_ascii=False))


main()