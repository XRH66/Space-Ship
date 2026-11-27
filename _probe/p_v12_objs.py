import bpy, sys, os, importlib.util, json
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
names = m.build({"collection": col})
for nm in names:
    ob = bpy.data.objects.get(nm)
    if ob is None:
        print("MISSING", nm); continue
    vs = [v.co for v in ob.data.vertices]
    bb = [[round(min(v[i] for v in vs),2) for i in range(3)], [round(max(v[i] for v in vs),2) for i in range(3)]] if vs else None
    print("OBJ", nm, "v=", len(vs), "f=", len(ob.data.polygons), "bb=", bb)
print("DONE")
