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
for nm in names:
    ob = bpy.data.objects[nm]
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    non2 = [e for e in bm.edges if len(e.link_faces) > 2]
    if bnd or non2:
        c = [[round(v, 3) for v in e.verts[0].co] + [round(v, 3) for v in e.verts[1].co] for e in bnd[:6]]
        print("NM", nm, "boundary", len(bnd), "over2", len(non2), c)
    bm.free()
print("DONE")
