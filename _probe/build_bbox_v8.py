
import bpy, bmesh, json, importlib.util, sys, os
ROOT = r"X:\General-Project\Space-Ship"
sys.path.insert(0, ROOT)
import spec
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
coll = bpy.data.collections.new("COL"); bpy.context.scene.collection.children.link(coll)
ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B0"}
mp = os.path.join(ROOT, r"modules\versions\mid08_v8.py")
sm = importlib.util.spec_from_file_location("m8", mp); mod = importlib.util.module_from_spec(sm); sm.loader.exec_module(mod)
names = mod.build(ctx)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for nm in names:
    ob = bpy.data.objects[nm]
    me = ob.evaluated_get(dg).to_mesh()
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    out[nm] = [[round(min(v[i] for v in vs), 4) for i in range(3)], [round(max(v[i] for v in vs), 4) for i in range(3)]]
    ob.evaluated_get(dg).to_mesh_clear()
print('DSH_RESULT ' + json.dumps(out))
