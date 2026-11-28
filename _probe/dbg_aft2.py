import bpy, sys, importlib.util
ROOT = 'X:/General-Project/Space-Ship'
sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
sm = importlib.util.spec_from_file_location('mfw', ROOT + '/modules/mod_B1_fwd_wedge.py')
m = importlib.util.module_from_spec(sm)
sys.modules['mfw'] = m
sm.loader.exec_module(m)
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
poly = m._poly_plan(4.50, 7.90, [(4.50,2.28),(7.90,2.28)], m.OUT_AFT2)
print('POLY', poly)
ob = kit.extrude_z('T', coll, poly, 3.9, 5.1, m.OR, bevel=0.0, seal=True)
zs = [v.co.z for v in ob.data.vertices]
print('SEED n', len(zs), 'z', round(min(zs),3), round(max(zs),3))
c1 = m._cut_top(m.A_A2, m.B_A2)
print('CUT_TOP co', c1[0], 'no', c1[1])
kit.chamfer_plane(ob, c1[0], c1[1])
zs = [v.co.z for v in ob.data.vertices]
print('AFTER_TOP n', len(zs), 'z', round(min(zs),3), round(max(zs),3))
c2 = m._cut_bot(m.A_A2, m.B_A2)
print('CUT_BOT co', c2[0], 'no', c2[1])
kit.chamfer_plane(ob, c2[0], c2[1])
zs = [v.co.z for v in ob.data.vertices]
print('AFTER_BOT n', len(zs), 'z', round(min(zs),3), round(max(zs),3))
print('DONE')