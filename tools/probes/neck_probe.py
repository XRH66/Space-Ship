import bpy, json, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
out={}
Y0,Y1=7.2,10.3
for o in bpy.data.objects:
    if o.type!='MESH': continue
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    reg=[v for v in vs if Y0<v.y<Y1]
    if not reg: continue
    d={'nv':len(reg),'x':[round(min(v.x for v in reg),3),round(max(v.x for v in reg),3)],
       'z':[round(min(v.z for v in reg),3),round(max(v.z for v in reg),3)],
       'y':[round(min(v.y for v in reg),3),round(max(v.y for v in reg),3)]}
    bm=bmesh.new(); bm.from_mesh(o.data)
    np_=0; worst=0
    for f in bm.faces:
        if len(f.verts)>3:
            n=f.normal; c=f.calc_center_median()
            dev=max(abs((v.co-c).dot(n)) for v in f.verts)
            if dev>0.002: np_+=1; worst=max(worst,dev)
    d['nonplanar']=np_; d['worst_mm']=round(worst*1000,1)
    d['thin_spikes']=sum(1 for f in bm.faces if f.calc_area()>1e-6 and min(e.calc_length() for e in f.edges)/max(e.calc_length() for e in f.edges)<0.02)
    out[o.name]=d
# collar ribs: z extents per rib
print('DSH_RESULT '+json.dumps(out))
