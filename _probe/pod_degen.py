# -*- coding: utf-8 -*-
import bpy, bmesh, sys, os, importlib.util
ROOT = r"X:\General-Project\Space-Ship"
if ROOT not in sys.path: sys.path.insert(0, ROOT)
MOD = os.path.join(ROOT, "modules", "mod_B5_pod_duc.py")
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
coll = bpy.data.collections.new("COL_probe"); bpy.context.scene.collection.children.link(coll)
import spec
ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B1"}
sp = importlib.util.spec_from_file_location("mod_probe", MOD)
mod = importlib.util.module_from_spec(sp); sys.modules["mod_probe"] = mod; sp.loader.exec_module(mod)
ob = mod.build_details(coll)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
obe = ob.evaluated_get(dg); me = obe.to_mesh()
bm = bmesh.new(); bm.from_mesh(me)
for f in bm.faces:
    if f.calc_area() < 1e-6:
        c = f.calc_center_median()
        print("DEGEN face verts=%d area=%.3e center=(%.4f, %.4f, %.4f) n=(%.3f,%.3f,%.3f)" % (len(f.verts), f.calc_area(), c.x, c.y, c.z, f.normal.x, f.normal.y, f.normal.z))
bm.free(); obe.to_mesh_clear()