import bpy, json
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
dg=bpy.context.evaluated_depsgraph_get()
def bvh(n): return BVHTree.FromObject(bpy.data.objects[n],dg)
d9=bpy.data.objects['MID_det_D9'];mw=d9.matrix_world
vs=[mw@v.co for v in d9.data.vertices]
xs=[v.x for v in vs];ys=[v.y for v in vs];zs=[v.z for v in vs]
r={'d9bb':[round(min(xs),3),round(max(xs),3),round(min(ys),3),round(max(ys),3),round(min(zs),3),round(max(zs),3)]}
for n in ['MID_liner_01','MID_armor_band_01','MID_frame_int_01']:
    if n not in bpy.data.objects: continue
    t=bvh(n); r[n]=round(min(t.find_nearest(v)[3] for v in vs),4)
# what's near D9 overall
near=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o==d9: continue
    t=BVHTree.FromObject(o,dg)
    dm=min(t.find_nearest(v)[3] or 9 for v in vs[::4])
    if dm<0.3: near.append((o.name,round(dm,4)))
r['near']=near
# endframe vs stringer/rail overlap
print('DSH_RESULT '+json.dumps(r))
