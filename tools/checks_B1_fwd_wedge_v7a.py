import bpy, bmesh, json, sys, os, importlib.util, math
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
from tools.asset_paths import resolve_asset
BLEND = resolve_asset('build/epochs/std_B2_cockpit_clay.blend')
bpy.ops.wm.open_mainfile(filepath=BLEND)
deps = bpy.context.evaluated_depsgraph_get()
cock = {}
for ob in list(bpy.data.objects):
    if ob.type != 'MESH':
        continue
    oe = ob.evaluated_get(deps)
    me = oe.to_mesh()
    mw = ob.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    ts = [list(t.vertices) for t in me.loop_triangles]
    if ts:
        cock[ob.name] = BVHTree.FromPolygons(vs, ts)
    oe.to_mesh_clear()
print('COCKPIT_OBJS', sorted(cock.keys()))
# 清场并 build 本模块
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
res = {}
for nm in names:
    if nm == 'FWD_bow_wedge_01':
        continue
    ob = bpy.data.objects[nm]
    oe = ob.evaluated_get(dg)
    me = oe.to_mesh()
    mw = ob.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    ts = [list(t.vertices) for t in me.loop_triangles]
    tree = BVHTree.FromPolygons(vs, ts)
    hits = {}
    for cn, ct in cock.items():
        h = tree.overlap(ct)
        if h:
            hits[cn] = len(h)
    oe.to_mesh_clear()
    if hits:
        res[nm] = hits
print('BVH_HITS ' + json.dumps(res, ensure_ascii=False))
print('DONE')