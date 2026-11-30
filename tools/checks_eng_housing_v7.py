# -*- coding: utf-8 -*-
"""ENG_housing v7 交付门禁 + 12 件冻结对象零漂移核对。

Run:
  blender -b --factory-startup --python-exit-code 1 --python tools/checks_eng_housing_v7.py
"""
import bpy
import bmesh
import hashlib
import json
import os
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
V6 = resolve_asset("build/samples/eng_housing_v6.blend")
V7 = resolve_asset("build/samples/eng_housing_v7.blend")

FROZEN = [
    "ENG_upper_fwd_01", "ENG_upper_mech_01", "ENG_intake_vanes_01",
    "ENG_top_grille_01", "ENG_pod_upper_01", "ENG_pod_lower_01",
    "ENG_pod_waist_core_01", "ENG_front_ducts_01", "ENG_aft_vents_01",
    "ENG_pylon_01", "ENG_pipes_01", "ENG_seam_collar_01",
]


def signature(ob):
    me = ob.data
    h = hashlib.sha1()
    for row in ob.matrix_world:
        h.update(("%.7f,%.7f,%.7f,%.7f;" % tuple(row)).encode())
    for v in me.vertices:
        h.update(("%.6f,%.6f,%.6f;" % (v.co.x, v.co.y, v.co.z)).encode())
    for p in me.polygons:
        h.update((",".join(str(i) for i in p.vertices) + "|" + str(p.material_index) + ";").encode())
    return h.hexdigest(), len(me.vertices), len(me.polygons)


def evaluated_stats(ob, dg):
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
    em = 0
    for f in bm.faces:
        if f.material_index < len(slots) and slots[f.material_index] == "M_Emissive_Core":
            em += 1
    bb = [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]]
    for v in bm.verts:
        p = obe.matrix_world @ v.co
        for i in range(3):
            bb[0][i] = min(bb[0][i], p[i])
            bb[1][i] = max(bb[1][i], p[i])
    bm.free()
    obe.to_mesh_clear()
    return {"tris": tris, "nonmanifold": nm, "degenerate": dg_faces,
            "slots": slots, "em_faces": em,
            "bbox": [[round(v, 4) for v in bb[0]], [round(v, 4) for v in bb[1]]]}


def load(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def hit(scene, dg, origin, direction):
    res = scene.ray_cast(dg, Vector(origin), Vector(direction), distance=40.0)
    hit_ok, loc, nor, idx, ob, mat = res
    if not hit_ok or ob is None:
        return {"hit": False}
    mi = ob.data.polygons[idx].material_index if idx < len(ob.data.polygons) else None
    name = ob.data.materials[mi].name if mi is not None and mi < len(ob.data.materials) else None
    return {"hit": True, "object": ob.name, "y": round(float(loc.y), 4),
            "material": name}


def main():
    # ---- v6 冻结对象基线
    load(V6)
    base = {}
    for nm in FROZEN:
        ob = bpy.data.objects.get(nm)
        base[nm] = signature(ob) if ob else None

    # ---- v7 目标文件
    dg = load(V7)
    scene = bpy.context.scene
    frozen = {}
    for nm in FROZEN:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            frozen[nm] = {"exists": False, "match": False}
            continue
        sig = signature(ob)
        m = base.get(nm)
        frozen[nm] = {"exists": True, "match": bool(m and sig == m),
                      "sig": sig[0], "verts": sig[1], "faces": sig[2]}

    stats = {ob.name: evaluated_stats(ob, dg) for ob in bpy.data.objects if ob.type == "MESH"}
    tot_tris = sum(s["tris"] for s in stats.values())
    tot_nm = sum(s["nonmanifold"] for s in stats.values())
    tot_dg = sum(s["degenerate"] for s in stats.values())
    bad_slots = [nm for nm, s in stats.items() if not s["slots"]]
    bb = [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]]
    for s in stats.values():
        for i in range(3):
            bb[0][i] = min(bb[0][i], s["bbox"][0][i])
            bb[1][i] = max(bb[1][i], s["bbox"][1][i])
    em = {nm: s["em_faces"] for nm, s in stats.items() if s["em_faces"]}

    rays = {
        "upper_core": ((4.8907, 28.0, 4.5325), (0.0, -1.0, 0.0), 21.5, "M_Emissive_Core", "deep"),
        "lower_core": ((4.6500, 28.0, -3.1000), (0.0, -1.0, 0.0), 20.2, "M_Emissive_Core", "deep"),
        "aft_core": ((7.5000, 28.0, -0.1000), (0.0, -1.0, 0.0), 22.2, "M_Emissive_Core", "deep"),
        "upper_petal": ((5.8107, 28.0, 4.5325), (0.0, -1.0, 0.0), 22.5, "M_Gunmetal", "protrude"),
    }
    ray_res = {}
    for k, (o, d, limit, mat, mode) in rays.items():
        h = hit(scene, dg, o, d)
        y = h.get("y", 999.0)
        ok_depth = (y <= limit) if mode == "deep" else (y >= limit)
        h["pass"] = bool(h.get("hit") and ok_depth and h.get("material") == mat)
        h["limit"] = limit
        h["mode"] = mode
        ray_res[k] = h

    frozen_all = all(v.get("match") for v in frozen.values())
    out = {
        "ok": True,
        "frozen_ok": frozen_all,
        "frozen": frozen,
        "triangles": tot_tris,
        "nonmanifold": tot_nm,
        "degenerate": tot_dg,
        "bad_material_slots": bad_slots,
        "bbox": [[round(v, 4) for v in bb[0]], [round(v, 4) for v in bb[1]]],
        "x_ok": bool(bb[0][0] >= 3.45 and bb[1][0] <= 9.10),
        "tris_ok": bool(tot_tris <= 34000),
        "topology_ok": bool(tot_nm == 0 and tot_dg == 0 and not bad_slots),
        "em_faces": em,
        "em_nozzles_ok": bool(len(em) >= 3),
        "rays": ray_res,
        "rays_ok": all(v.get("pass") for v in ray_res.values()),
    }
    print("DSH_CHECK " + json.dumps(out, ensure_ascii=False))


main()