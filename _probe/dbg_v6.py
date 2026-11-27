import bpy, bmesh, sys, os, importlib.util, collections
ROOT = r"X:\General-Project\Space-Ship"
sys.path.insert(0, ROOT)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
coll = bpy.data.collections.new("B1")
bpy.context.scene.collection.children.link(coll)
import spec
p = os.path.join(ROOT, "modules", "mod_B1_eng_housing.py")
sm = importlib.util.spec_from_file_location("mod_debug", p)
mod = importlib.util.module_from_spec(sm)
sm.loader.exec_module(mod)
names = mod.build({"collection": coll})
bpy.context.view_layer.update()

def scan(name, use_bevel):
    ob = bpy.data.objects[name]
    for m in ob.modifiers:
        if m.type in ("BEVEL", "WEIGHTED_NORMAL"):
            m.show_viewport = use_bevel if m.type == "BEVEL" else True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    degen = [f for f in bm.faces if f.calc_area() < 1e-6]
    info = []
    for f in degen[:8]:
        c = f.calc_center_median()
        mi = f.material_index
        mat = me.materials[mi].name if (me.materials and mi < len(me.materials) and me.materials[mi]) else "?"
        info.append([mat, round(c.x, 3), round(c.y, 3), round(c.z, 3), len(f.verts)])
    out = {"name": name, "bevel": use_bevel, "degen": len(degen), "examples": info}
    bm.free()
    obe.to_mesh_clear()
    return out

res = []
for nm in names:
    for ub in (False, True):
        res.append(scan(nm, ub))
print("DSH_DEBUG " + __import__("json").dumps(res, ensure_ascii=False))
