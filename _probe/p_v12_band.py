import bpy, bmesh, sys, os, importlib.util
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
def nm(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    b = len([e for e in bm.edges if len(e.link_faces)!=2])
    bm.free(); return b
ob = m.surface_patch("T_b1", col, ["slope_lo","lip_lo","lip_lo_end"], m.Y_EDGE0, m.YB - m.SM*0.5,
                     m.ZBAND - m.SM*0.5, None, 0.0, m.SHELL_T, 0, 0.0, True)
print("B1 pre v", len(ob.data.vertices), "nonmanifold", nm(ob))
pr = m.silhouette_prism(col)
print("PRISM v", len(pr.data.vertices), "nonmanifold", nm(pr))
m.clip_to_silhouette(ob)
print("B1 post v", len(ob.data.vertices), "nonmanifold", nm(ob))
ob2 = m.surface_patch("T_b2", col, ["slope_lo","lip_lo","lip_lo_end"], m.YB + m.SM*0.5, m.Y_REAR,
                      m.ZBAND - m.SM*0.5, None, 0.0, m.SHELL_T, 0, 0.0, True)
print("B2 pre v", len(ob2.data.vertices), "nonmanifold", nm(ob2))
m.clip_to_silhouette(ob2)
print("B2 post v", len(ob2.data.vertices), "nonmanifold", nm(ob2))
print("DONE")
