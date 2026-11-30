# -*- coding: utf-8 -*-
"""checks_trs_mid_v1 —— TRS_mid v1 验收核验（只读，不写 .blend）

做 5 件事：
  1 逐对象拓扑：nonmanifold / degenerate / tris / 材质槽
  2 包线：X 4.33..7.10、Y -3.75..10.22、Z 0..4.31
  3 与 build/epochs/_archive/mid08_epoch1_clay_done.blend 全部 MID_* 网格级 BVH 相交（resolver 自动回落）
  4 与 R4 装配里的 FWD 甲板底净距（顶面朝上的顶点逐点向上打射线）
  5 08 内缘（shoulder/cap 7.0922）净距

跑法：blender -b --factory-startup --python tools/checks_trs_mid_v1.py
"""
import json
import os
import sys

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
from tools.asset_paths import resolve_asset

SAMPLE = os.path.join(ROOT, "build", "samples", "trs_mid_v1.blend")
EPOCH = resolve_asset("build/epochs/mid08_epoch1_clay_done.blend")
ASSEMBLY = resolve_asset("build/samples/ship_assembly_r4_preview.blend")


def _load_objs(path, prefixes):
    """只追加指定前缀对象（不链接场景，不改当前文件）。"""
    with bpy.data.libraries.load(path, link=False) as (df, dt):
        dt.objects = [n for n in df.objects if any(n.startswith(p) for p in prefixes)]
    return [o for o in dt.objects if o is not None]


def _bvh(objs):
    verts, faces = [], []
    for ob in objs:
        if ob.type != "MESH":
            continue
        mw = ob.matrix_world
        base = len(verts)
        me = ob.data
        vs = [mw @ v.co for v in me.vertices]
        verts.extend([tuple(v) for v in vs])
        for p in me.polygons:
            idx = [base + i for i in p.vertices]
            for k in range(1, len(idx) - 1):
                faces.append((idx[0], idx[k], idx[k + 1]))
    return BVHTree.FromPolygons(verts, faces, all_triangles=True)


def _stats(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg_f = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
    ok = bool(slots) and all(f.material_index < len(slots) for f in bm.faces)
    pts = [obe.matrix_world @ v.co for v in bm.verts]
    bm.free()
    obe.to_mesh_clear()
    bb = None
    if pts:
        bb = [[round(min(p[i] for p in pts), 4) for i in range(3)],
              [round(max(p[i] for p in pts), 4) for i in range(3)]]
    return {"nm": nm, "degen": dg_f, "tris": tris, "slots_ok": ok, "bbox": bb}


def main():
    bpy.ops.wm.open_mainfile(filepath=SAMPLE)
    ours = [o for o in bpy.data.objects if o.name.startswith("TRS_") and o.type == "MESH"]
    ours.sort(key=lambda o: o.name)
    res = {"sample": os.path.relpath(SAMPLE, ROOT), "objects": len(ours)}

    per = {}
    bb = None
    for ob in ours:
        s = _stats(ob)
        per[ob.name] = s
        if s["bbox"]:
            if bb is None:
                bb = [list(s["bbox"][0]), list(s["bbox"][1])]
            else:
                for i in range(3):
                    bb[0][i] = min(bb[0][i], s["bbox"][0][i])
                    bb[1][i] = max(bb[1][i], s["bbox"][1][i])
    res["per_object"] = per
    res["tris"] = sum(v["tris"] for v in per.values())
    res["nonmanifold"] = sum(v["nm"] for v in per.values())
    res["degenerate"] = sum(v["degen"] for v in per.values())
    res["bad_slots"] = [k for k, v in per.items() if not v["slots_ok"]]
    res["bbox"] = bb
    res["bbox_ok"] = bool(bb and bb[0][0] >= 4.32 and bb[1][0] <= 7.101
                         and bb[0][1] >= -3.751 and bb[1][1] <= 10.221
                         and bb[0][2] >= -0.001 and bb[1][2] <= 4.311)

    # ---- 与冻结 08 网格级 BVH
    mids = _load_objs(EPOCH, ["MID_"])
    bvh_ours = kit.bvh_overlap_pairs(ours, mids)
    res["mid08_objects"] = len([o for o in mids if o.type == "MESH"])
    res["mid08_hits"] = [[a, b, n] for (a, b, n) in bvh_ours]
    res["mid08_clear"] = round(float(spec.INTERFACES["MID_08"]["shoulder_x_in"]) - bb[1][0], 4)

    # ---- 与 R4 FWD 甲板底净距（顶面朝上顶点逐点向上打射线）
    decks = _load_objs(ASSEMBLY, ["FWD_deck_", "FWD_core_deck_"])
    dbvh = _bvh(decks)
    dg = bpy.context.evaluated_depsgraph_get()
    worst = None
    root_n = 0
    root_worst = None
    n_ray = 0
    for ob in ours:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        mw = obe.matrix_world
        verts = [mw @ v.co for v in me.vertices]
        for p in me.polygons:
            n = (mw.to_3x3() @ p.normal)
            if n.z < 0.35:
                continue
            c = p.center
            hit, nor, idx, dist = dbvh.ray_cast(Vector((c.x, c.y, 3.0)), Vector((0.0, 0.0, 1.0)), 4.0)
            if hit is None:
                continue
            gap = hit.z - max(v.z for v in [mw @ me.vertices[i].co for i in p.vertices])
            # X < 4.36 是芯壁/承台 20 mm 埋入登记区（spec.MASKS.bvh_whitelist），单列统计
            if c.x < 4.36:
                root_n += 1
                if root_worst is None or gap < root_worst[0]:
                    root_worst = [round(gap, 4), ob.name, [round(c.x, 3), round(c.y, 3), round(c.z, 3)]]
                continue
            n_ray += 1
            if worst is None or gap < worst[0]:
                worst = [round(gap, 4), ob.name, [round(c.x, 3), round(c.y, 3), round(c.z, 3)]]
        obe.to_mesh_clear()
    res["deck_probe_faces"] = n_ray
    res["deck_min_gap"] = worst
    res["root_embed_probes"] = root_n
    res["root_embed_min_gap"] = root_worst

    res["pass"] = {
        "topology": res["nonmanifold"] == 0 and res["degenerate"] == 0 and not res["bad_slots"],
        "tris": res["tris"] <= 28000,
        "bbox": res["bbox_ok"],
        "mid08_clear": res["mid08_clear"] >= 0.0,
        "mid08_bvh": len(res["mid08_hits"]) == 0,
        "deck": (worst is None) or (worst[0] >= 0.0),
    }
    res["ok"] = all(res["pass"].values())
    print("DSH_CHECK " + json.dumps(res, ensure_ascii=False))


main()
