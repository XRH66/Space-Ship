import bpy, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
dg=bpy.context.evaluated_depsgraph_get()
out=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world
    vs=[mw@v.co for v in o.data.vertices]
    if not vs: continue
    xs=[v.x for v in vs];ys=[v.y for v in vs];zs=[v.z for v in vs]
    bb=(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))
    if bb[3]<6.9 or bb[2]>7.8: continue
    if bb[5]<-3.6 or bb[4]>-1.4: continue
    mats=[m.name for m in o.data.materials if m]
    out.append(dict(n=o.name,p=o.parent.name if o.parent else None,bb=[round(x,3) for x in bb],nv=len(vs),mat=mats,mods=[m.type for m in o.modifiers],props={k:str(o[k]) for k in o.keys() if not k.startswith('_')}))
print('DSH_RESULT '+json.dumps(out))
