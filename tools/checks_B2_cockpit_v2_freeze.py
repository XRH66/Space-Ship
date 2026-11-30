# -*- coding: utf-8 -*-
"""冻结件零漂移核对：cockpit_v1.blend（6 件）vs cockpit_v2.blend（10 件）"""
import bpy, bmesh, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset

FROZEN = ["CPK_frame_01", "CPK_glass_01", "CPK_interior_01",
          "CPK_console_01", "CPK_seat_01", "FWD_jaw_01"]


def stats(path, names):
    bpy.ops.wm.open_mainfile(filepath=path)
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob is None:
            out[n] = None
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        dgn = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        vs = [obe.matrix_world @ v.co for v in bm.verts]
        bb = [[round(min(v[i] for v in vs), 4) for i in range(3)],
              [round(max(v[i] for v in vs), 4) for i in range(3)]] if vs else None
        slots = [s.material.name for s in ob.material_slots if s.material]
        out[n] = {"tris": tris, "nm": nm, "degen": dgn, "bbox": bb, "slots": slots}
        bm.free()
        obe.to_mesh_clear()
    return out


a = stats(resolve_asset("build/samples/cockpit_v1.blend"), FROZEN)
b = stats(resolve_asset("build/samples/cockpit_v2.blend"), FROZEN)
ok = True
rep = {}
for n in FROZEN:
    same = a[n] == b[n]
    ok = ok and same
    rep[n] = {"v1": a[n], "v2": b[n], "identical": same}
print("DSH_FREEZE " + json.dumps({"ok": ok, "per": rep}, ensure_ascii=False))