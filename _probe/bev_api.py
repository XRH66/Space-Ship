import bpy
bpy.ops.mesh.primitive_cube_add(size=1.0)
ob = bpy.context.object
me = ob.data
print('HAS_PROP', hasattr(me.edges[0], 'bevel_weight'))
print('ATTRS', [a.name for a in me.attributes])
try:
    a = me.attributes.get('bevel_weight_edge') or me.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE')
    for e in me.edges:
        a.data[e.index].value = 1.0
    print('WEIGHT_SET', len(a.data))
except Exception as ex:
    print('WEIGHT_ERR', repr(ex))
b = ob.modifiers.new('B', 'BEVEL')
b.width = 0.2; b.segments = 2; b.limit_method = 'WEIGHT'
dg = bpy.context.evaluated_depsgraph_get()
obe = ob.evaluated_get(dg)
m2 = obe.to_mesh()
print('VERTS', len(m2.vertices), 'FACES', len(m2.polygons))
obe.to_mesh_clear()
print('DONE')