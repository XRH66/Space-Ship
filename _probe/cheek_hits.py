import bpy, bmesh, json, sys, os, importlib.util
from mathutils.bvhtree import BVHTree
ROOT = 'X:/General-Project/Space-Ship'
sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
BLEND = os.path.join(ROOT, 'build/epochs/std_B2_cockpit_clay.blend')
bpy.ops.wm.open_mainfile(filepath=BLEND)
deps = bpy.context.evaluated_depsgraph_get()
ct = None
for ob in bpy.data.objects:
    if ob.name != 'CPK_ext_tools_01':
        continue
    oe = ob.evaluated_get(deps)
    me = oe.to_mesh()
    mw = ob.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    ts = [list(t.vertices) for t in me.loop_triangles]
    ct = BVHTree.FromPolygons(vs, ts)
    ctv = [tuple(sum((vs[i] for i in t), vs[t[0]] * 0.0) / 3.0) for t in ts]
    oe.to_mesh_clear()
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
coll = bpy.data.collections.new('COL')
bpy.context.scene.collection.children.link(coll)
sm = importlib.util.spec_from_file_location('mfw', ROOT + '/modules/mod_B1_fwd_wedge.py')
m = importlib.util.module_from_spec(sm)
sys.modules['mfw'] = m
sm.loader.exec_module(m)
ctx = {'spec': spec, 'collection': coll, 'side': 'R', 'batch': 'B1'}
names = m.build(ctx)
dg = bpy.context.evaluated_depsgraph_get()
ob = bpy.data.objects['FWD_cheek_01']
oe = ob.evaluated_get(dg)
me = oe.to_mesh()
mw = ob.matrix_world
vs = [mw @ v.co for v in me.vertices]
me.calc_loop_triangles()
ts = [list(t.vertices) for t in me.loop_triangles]
tree = BVHTree.FromPolygons(vs, ts)
hits = tree.overlap(ct)
print('HITS', len(hits))
seen = []
for ia, ib in hits:
    t = ts[ia]
    c = (vs[t[0]] + vs[t[1]] + vs[t[2]]) / 3.0
    seen.append((round(c.x,3), round(c.y,3), round(c.z,3)))
seen.sort()
print('SAMPLE', seen[:30])
print('DONE')