import bpy, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13e.blend")
out={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    if not (o.name.startswith('MID_neck') or o.name.startswith('MID_collar') or o.name.startswith('MID_lamp')): continue
    me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs=[o.matrix_world@v.co for v in me.vertices]
    out[o.name]={'nv':len(vs),'nf':len(me.polygons),'mods':[m.type for m in o.modifiers],
      'x':[round(min(v.x for v in vs),3),round(max(v.x for v in vs),3)],
      'y':[round(min(v.y for v in vs),3),round(max(v.y for v in vs),3)],
      'z':[round(min(v.z for v in vs),3),round(max(v.z for v in vs),3)],
      'rot':[round(a,3) for a in o.rotation_euler],'loc':[round(a,3) for a in o.location]}
    # per material island bounds
    if o.name=='MID_neck_blk_01':
        isl={}
        for p in me.polygons:
            for i in p.vertices:
                v=o.matrix_world@me.vertices[i].co
                k=p.material_index
                b=isl.setdefault(k,[9,-9,9,-9,9,-9])
                b[0]=min(b[0],v.x);b[1]=max(b[1],v.x);b[2]=min(b[2],v.y);b[3]=max(b[3],v.y);b[4]=min(b[4],v.z);b[5]=max(b[5],v.z)
        out[o.name]['by_mat']={k:[round(x,2) for x in b] for k,b in isl.items()}
print('DSH_RESULT '+json.dumps(out))
