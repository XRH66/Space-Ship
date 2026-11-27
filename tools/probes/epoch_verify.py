import bpy,json,bmesh
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/epochs/mid08_epoch1_clay_done.blend")
nm=0;tris=0;mats=set();objs=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    objs.append((o.name,[m.name for m in o.data.materials if m]))
    bm=bmesh.new();bm.from_mesh(o.data)
    nm+=sum(1 for e in bm.edges if not e.is_manifold); tris+=sum(len(f.verts)-2 for f in bm.faces); bm.free()
    mats|={m.name for m in o.data.materials if m}
print('DSH_RESULT '+json.dumps({'objects':len(bpy.data.objects),'meshes':len(objs),'nonmanifold':nm,'tris':tris,'mats':sorted(mats),'list':objs},ensure_ascii=False))
