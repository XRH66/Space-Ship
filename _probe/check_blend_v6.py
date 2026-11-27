import bpy, bmesh, json
names = sorted(o.name for o in bpy.data.objects if o.name.startswith("ENG_"))
dg = bpy.context.evaluated_depsgraph_get()
tris = nm = degen = 0
bad = []
lo = [1e9, 1e9, 1e9]
hi = [-1e9, -1e9, -1e9]
for n in names:
    ob = bpy.data.objects[n]
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    tris += sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    nm += sum(1 for e in bm.edges if len(e.link_faces) != 2)
    degen += sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
    if not slots or any(f.material_index >= len(slots) for f in bm.faces):
        bad.append(n)
    for v in bm.verts:
        p = obe.matrix_world @ v.co
        for i in range(3):
            lo[i] = min(lo[i], p[i])
            hi[i] = max(hi[i], p[i])
    bm.free()
    obe.to_mesh_clear()
print("DSH_CHECK " + json.dumps({"file": bpy.data.filepath, "objects": len(names), "tris": tris,
    "nonmanifold": nm, "degenerate": degen, "bad_slots": bad,
    "bbox": [[round(v, 4) for v in lo], [round(v, 4) for v in hi]]}, ensure_ascii=False))
