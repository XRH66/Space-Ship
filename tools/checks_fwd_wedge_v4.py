# -*- coding: utf-8 -*-
"""FWD_wedge v4 验收：10 件冻结对象与 v3 零漂移指纹 + 拓扑 + 18 颗冻结螺栓零悬空。"""
import bpy, bmesh, json, os, sys, hashlib
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
V3 = resolve_asset(ARGV[0] if len(ARGV) > 0 else "build/samples/fwd_wedge_v3.blend")
V4 = resolve_asset(ARGV[1] if len(ARGV) > 1 else "build/samples/fwd_wedge_v4.blend")
FREEZE = ["FWD_core_fwd_01", "FWD_core_mid_01", "FWD_bow_wedge_01",
          "FWD_shoulder_front_01", "FWD_shoulder_aft_01", "FWD_deck_mid_01",
          "FWD_seam_baffle_01", "FWD_waist_truss_01", "FWD_bow_hardware_01",
          "FWD_bolts_01"]


def load(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()


def fingerprint(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    mw = obe.matrix_world
    coords = []
    for v in me.vertices:
        w = mw @ v.co
        coords.append((round(w.x, 6), round(w.y, 6), round(w.z, 6)))
    coords.sort()
    h = hashlib.sha256(repr(coords).encode()).hexdigest()[:20]
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg_n = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    bm.free()
    slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
    out = {"hash": h, "verts": len(coords), "tris": tri, "nm": nm, "dg": dg_n,
           "slots": slots,
           "bbox": [[round(min(p[i] for p in coords), 5), round(max(p[i] for p in coords), 5)] for i in range(3)]}
    obe.to_mesh_clear()
    return out


report = {"v3": V3, "v4": V4, "freeze": {}, "bolt_support": None, "armor": None}

load(V3)
v3 = {}
for n in FREEZE:
    v3[n] = fingerprint(bpy.data.objects[n])

load(V4)
drift = []
for n in FREEZE:
    b = fingerprint(bpy.data.objects[n])
    a = v3[n]
    same = (a["hash"] == b["hash"] and a["tris"] == b["tris"] and a["slots"] == b["slots"])
    if not same:
        drift.append({"name": n, "v3": a, "v4": b})
    report["freeze"][n] = {"same": same, "hash": b["hash"], "tris": b["tris"], "nm": b["nm"], "dg": b["dg"]}
report["freeze_drift"] = drift

# armor 拓扑
arm = bpy.data.objects["FWD_armor_plates_01"]
report["armor"] = fingerprint(arm)

# 18 颗肩后螺栓：按连通岛取 bbox 中心，向下投影到 armor 顶面
dg = bpy.context.evaluated_depsgraph_get()
obe = arm.evaluated_get(dg)
ame = obe.to_mesh()
bm = bmesh.new(); bm.from_mesh(ame)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
seen = set(); islands = []
for f in bm.faces:
    if f.index in seen:
        continue
    stack = [f]; seen.add(f.index); vs = []
    while stack:
        cur = stack.pop()
        for v in cur.verts:
            vs.append(v)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in seen:
                    seen.add(nf.index); stack.append(nf)
    islands.append(vs)
bm.free(); obe.to_mesh_clear()

bolts = bpy.data.objects["FWD_bolts_01"]
bobe = bolts.evaluated_get(dg)
bme = bobe.to_mesh()
bbm = bmesh.new(); bbm.from_mesh(bme)
bbm.verts.ensure_lookup_table(); bbm.faces.ensure_lookup_table()
seen = set(); bolt_islands = []
for f in bbm.faces:
    if f.index in seen:
        continue
    stack = [f]; seen.add(f.index); vs = []
    while stack:
        cur = stack.pop()
        for v in cur.verts:
            vs.append(v)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in seen:
                    seen.add(nf.index); stack.append(nf)
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    bolt_islands.append({"x": 0.5 * (min(xs) + max(xs)), "y": 0.5 * (min(ys) + max(ys)),
                         "z0": min(zs), "z1": max(zs)})
bbm.free(); bobe.to_mesh_clear()

# armor 的 BVH（世界 = 本地）
support = []
for b in bolt_islands:
    if not (3.30 <= b["x"] <= 5.55 and -9.50 <= b["y"] <= -5.10 and b["z0"] > 4.5):
        continue
    hit, loc, nor, idx = arm.ray_cast(Vector((b["x"], b["y"], 4.84)), Vector((0, 0, -1)))
    support.append({"x": round(b["x"], 3), "y": round(b["y"], 3),
                    "z0": round(b["z0"], 4),
                    "hit": None if not hit else round(loc.z, 4),
                    "gap": None if not hit else round(b["z0"] - loc.z, 4),
                    "ok": bool(hit and abs(loc.z - 4.830) < 0.003 and abs(b["z0"] - 4.830) < 0.006)})
support.sort(key=lambda r: (r["y"], r["x"]))
report["bolt_support"] = {"n": len(support), "bad": [r for r in support if not r["ok"]], "all": support}

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTJ = os.path.join(ROOT, "build", "fwd_wedge_v4_check.json")
with open(OUTJ, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1)
print("DSH_CHECK " + json.dumps(report, ensure_ascii=False))
