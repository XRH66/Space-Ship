# -*- coding: utf-8 -*-
import bpy, bmesh, sys, os, json, importlib.util
ROOT = r"X:\General-Project\Space-Ship"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
MOD = os.path.join(ROOT, "modules", "mod_B5_pod_duc.py")
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
scene = bpy.context.scene
coll = bpy.data.collections.new("COL_probe")
scene.collection.children.link(coll)
ctx = {"spec": __import__("spec"), "collection": coll, "side": "R", "batch": "B1"}
sp = importlib.util.spec_from_file_location("mod_probe", MOD)
mod = importlib.util.module_from_spec(sp)
sys.modules["mod_probe"] = mod
sp.loader.exec_module(mod)
names = mod.build(ctx)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for n in names:
    ob = bpy.data.objects[n]
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    pts = [obe.matrix_world @ v.co for v in me.vertices]
    bb = [[round(min(p[i] for p in pts), 5), ] for i in range(3)]
    lo = [round(min(p[i] for p in pts), 5) for i in range(3)]
    hi = [round(max(p[i] for p in pts), 5) for i in range(3)]
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg2 = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    bm.free(); obe.to_mesh_clear()
    out[n] = {"bbox": [lo, hi], "tris": tris, "nm": nm, "degen": dg2}
print("PROBE " + json.dumps(out, ensure_ascii=False))