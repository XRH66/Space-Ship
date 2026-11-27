import bpy, json, bmesh
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
out=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    seen=set()
    for v0 in bm.verts:
        if v0.index in seen: continue
        st=[v0]; isl=[]; seen.add(v0.index)
        while st:
            v=st.pop(); isl.append(v)
            for e in v.link_edges:
                w=e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        xs=[v.co.x for v in isl];ys=[v.co.y for v in isl];zs=[v.co.z for v in isl]
        bb=(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))
        if bb[3]<7.0 or bb[2]>8.7 or bb[5]<-3.6 or bb[4]>-1.4: continue
        sz=max(bb[1]-bb[0],bb[3]-bb[2],bb[5]-bb[4])
        pass
        mi=set()
        for v in isl:
            for f in v.link_faces: mi.add(o.data.materials[f.material_index].name if o.data.materials else None)
        out.append(dict(n=o.name,nv=len(isl),bb=[round(x,3) for x in bb],mat=sorted(m for m in mi if m)))
    bm.free()
print('DSH_RESULT '+json.dumps(out))
