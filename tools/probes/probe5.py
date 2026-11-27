import bpy, json
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
dg=bpy.context.evaluated_depsgraph_get()
r={}
L=bpy.data.objects['MID_lamp_01'];vs=[L.matrix_world@v.co for v in L.data.vertices]
r['lampbb']=[round(f(getattr(v,a) for v in vs),3) for a in 'xyz' for f in (min,max)]
for n in ['MID_collar_01','MID_cap_01','MID_endframe_rear_01']:
    t=BVHTree.FromObject(bpy.data.objects[n],dg); r['lamp_'+n]=round(min(t.find_nearest(v)[3] for v in vs),4)
# collar top verts
C=bpy.data.objects['MID_collar_01'];cv=[C.matrix_world@v.co for v in C.data.vertices]
r['collar_xz_at_y7.281']=sorted({(round(v.x,3),round(v.z,3)) for v in cv if abs(v.y-7.281)<0.003})
# stringer/rail overlap with endframe
E=BVHTree.FromObject(bpy.data.objects['MID_endframe_rear_01'],dg)
F=BVHTree.FromObject(bpy.data.objects['MID_frame_int_01'],dg)
r['frame_int_x_endframe_overlaps']=len(E.overlap(F))
B2=BVHTree.FromObject(bpy.data.objects['MID_armor_band_02'],dg)
r['frame_int_x_band02_overlaps']=len(B2.overlap(F))
r['Y']=dict(ZT=None)
print('DSH_RESULT '+json.dumps(r))
