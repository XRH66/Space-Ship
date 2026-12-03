import bpy, sys, math
from mathutils import Vector
src = open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8').read()
ns = {'__name__': 'probe'}; exec(src[:src.index('def build_group_old')], ns)
ng = ns['build_group']()
attr_face = None
for n in ng.nodes:
    if n.bl_idname == 'GeometryNodeStoreNamedAttribute' and n.domain == 'FACE' and n.data_type == 'FLOAT_VECTOR':
        attr_face = n.inputs['Name'].default_value
def mk(name, kind, rot, scale, parent_rot=None):
    if kind == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=2, end_fill_type='NOTHING')
    o = bpy.context.object; o.name = name; o.rotation_euler = rot; o.scale = scale
    if parent_rot:
        e = bpy.data.objects.new(name + '_P', None); bpy.context.scene.collection.objects.link(e); e.rotation_euler = parent_rot
        o.parent = e
    o.modifiers.new('GN', 'NODES').node_group = ng
    return o
cases = [('sphere_ns_tilt', 'sphere', (math.radians(30), 0, 0), (1, 1, 3), None),
         ('sphere_ns_parent', 'sphere', (0, 0, math.radians(45)), (2, 1, 1), (0, math.radians(40), 0)),
         ('cyl_mirror', 'cylinder', (math.radians(60), 0, 0), (-1, 1, 1), None),
         ('sphere_uniform_tilt', 'sphere', (math.radians(30), 0, 0), (2, 2, 2), None)]
objs = [(c[0], mk(*c)) for c in cases]
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
g = Vector((0, 0, -1)); out = {}
for name, o in objs:
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world.to_3x3(); NM = M.inverted_safe().transposed()
    att = me.attributes[attr_face]; worst = 0.0; worst_tan = 0.0; n_ok = 0; errs = []; downs = []
    for p in me.polygons:
        nw = (NM @ p.normal).normalized()
        tw = g - g.dot(nw) * nw
        if tw.length < 1e-3: continue
        tw.normalize(); n_ok += 1
        c = M @ Vector(att.data[p.index].vector)
        if c.length < 1e-9: worst = max(worst, 9); continue
        c.normalize()
        e = (c - tw).length; errs.append(e); downs.append(c.dot(g)); worst = max(worst, e); worst_tan = max(worst_tan, abs(c.dot(nw)))
    errs.sort(); out[name] = dict(faces=n_ok, max_err=round(worst, 4), p50=round(errs[len(errs)//2],4), p90=round(errs[int(len(errs)*.9)],4), over_5deg=sum(e>0.087 for e in errs), uphill=sum(d< -1e-6 for d in downs))
    ev.to_mesh_clear()
print('SCALE_RESULT', out)
