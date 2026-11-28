import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
old = '''    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    _clean(ob, 2e-4, 1e-5)
    return ob'''
new = '''    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    bm2 = bmesh.new()
    bm2.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm2, dist=2e-4, edges=list(bm2.edges))
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(ob.data)
    bm2.free()
    return ob'''
assert old in t
t = t.replace(old, new)
open(MOD, 'w', encoding='utf-8').write(t)
print('PATCHED')