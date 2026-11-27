import bpy, bmesh, sys, os, importlib.util
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
names = m.build({"collection": col})
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for nm in ("MID_endframe_front_01", "MID_endframe_rear_01"):
    ob = bpy.data.objects[nm]
    for tag, me in (("base", ob.data), ("eval", ob.evaluated_get(dg).to_mesh())):
        bm = bmesh.new(); bm.from_mesh(me)
        bad = [f for f in bm.faces if f.calc_area() < 1e-6]
        print("DG", nm, tag, len(bad))
        for f in bad[:4]:
            print("   ", [[round(c, 4) for c in v.co] for v in f.verts])
        bm.free()
    print("counts", nm, len(ob.data.polygons))
print("DONE")
