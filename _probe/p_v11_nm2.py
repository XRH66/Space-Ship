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
for nm in ("MID_armor_band_01", "MID_cap_01", "MID_armor_shoulder_01", "MID_frame_01"):
    ob = bpy.data.objects[nm]
    bm = bmesh.new(); bm.from_mesh(ob.data)
    over = [e for e in bm.edges if len(e.link_faces) > 2]
    print("OVER", nm, len(over))
    for e in over[:5]:
        print("  ", [[round(v, 3) for v in vv.co] for vv in e.verts], len(e.link_faces))
    bm.free()
print("DONE")
