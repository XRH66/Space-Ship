
import bpy, bmesh
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v10b.blend")
ob = bpy.data.objects['MID_hatch_01']; me = ob.data
bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
bad = [e for e in bm.edges if not e.is_manifold]
print('BAD', len(bad))
for e in bad[:8]:
    print('EDGE', [tuple(round(c,4) for c in v.co) for v in e.verts])
