import bpy, json
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
dg=bpy.context.evaluated_depsgraph_get()
d9=bpy.data.objects['MID_det_D9'];vs=[d9.matrix_world@v.co for v in d9.data.vertices]
r={}
for n in ['MID_liner_01','MID_armor_band_01']:
    t=BVHTree.FromObject(bpy.data.objects[n],dg)
    ins=0;mx=0
    for v in vs:
        co,no,i,d=t.find_nearest(v)
        if (v-co).dot(no)<-1e-5: ins+=1; mx=max(mx,d)
    r[n]=dict(inside=ins,of=len(vs),maxpen=round(mx,4))
r['overlap_liner']=len(BVHTree.FromObject(bpy.data.objects['MID_liner_01'],dg).overlap(BVHTree.FromObject(d9,dg)))
print('DSH_RESULT '+json.dumps(r))
