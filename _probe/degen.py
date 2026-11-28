import bpy, bmesh, sys, importlib.util
ROOT = 'X:/General-Project/Space-Ship'
sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.data.collections.new('C')
bpy.context.scene.collection.children.link(coll)
sm = importlib.util.spec_from_file_location('mfw', ROOT + '/modules/mod_B1_fwd_wedge.py')
m = importlib.util.module_from_spec(sm)
sys.modules['mfw'] = m
sm.loader.exec_module(m)
ctx = {'spec': spec, 'collection': coll, 'side': 'R', 'batch': 'B1'}
names = m.build(ctx)
dg = bpy.context.evaluated_depsgraph_get()
for nm in names:
    ob = bpy.data.objects[nm]
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me)
    bad = [f for f in bm.faces if f.calc_area() < 1e-6]
    if bad:
        print('OBJ', nm, len(bad))
        for f in bad[:14]:
            c = f.calc_center_median()
            print('  F', [round(v, 3) for v in c], 'n', [round(v, 2) for v in f.normal])
    bm.free(); obe.to_mesh_clear()
print('DONE')