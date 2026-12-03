# -*- coding: utf-8 -*-
'''rigkit.py -- assembly primitives: islands, parenting, pivots, mirror bind.

No project pivot table lives here: ``route_by(predicate)`` is the extension
point.  ``add_pivot`` parents pivot to pivot for serial chains.  Evidence
and interference checks live in ``rigcheck.py`` so this file stays the
assembly layer.  Run ``--selftest``.
'''
import math
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector


def ensure_collection(parent, name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in [c.name for c in parent.children]:
        parent.children.link(col)
    return col


def move_to_collection(ob, target):
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    if ob.name not in target.objects:
        target.objects.link(ob)


def make_empty(name, location, collection, parent=None, display='PLAIN_AXES', size=0.8):
    '''Create/reuse an empty at a **world** location, optionally parented.'''
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = display
    ob.empty_display_size = size
    ob.location = Vector(location)
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)
    move_to_collection(ob, collection)
    if parent is not None:
        bpy.context.view_layer.update()
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
        ob.matrix_world = Matrix.Translation(Vector(location))
    ob['location_declared'] = [float(v) for v in location]
    return ob


def parent_keep_world(ob, pivot):
    '''Re-parent without moving the object; refresh the matrix first.

    Assigning ``ob.location`` does not update ``matrix_world`` immediately,
    so reading it before ``view_layer.update()`` returns a stale identity for
    a brand-new object.
    '''
    bpy.context.view_layer.update()
    world = ob.matrix_world.copy()
    ob.parent = pivot
    ob.matrix_parent_inverse = pivot.matrix_world.inverted()
    ob.matrix_world = world


def split_mesh_by_islands(ob, classify):
    '''Split a mesh on connected face islands; returns {name: object}.'''
    if ob is None or ob.type != 'MESH' or len(ob.data.polygons) == 0:
        return {}
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    visited = set()
    groups = {}
    for face in bm.faces:
        if face.index in visited:
            continue
        stack = [face]
        comp = []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            comp.append(cur)
            for edge in cur.edges:
                for nxt in edge.link_faces:
                    if nxt.index not in visited:
                        stack.append(nxt)
        verts = {v for f in comp for v in f.verts}
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
        name = classify(cx, cy, cz, (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
        groups.setdefault(name, []).extend(f.index for f in comp)
    bm.free()
    if len(groups) <= 1:
        only = next(iter(groups))
        ob.name = only
        ob.data.name = only
        return {only: ob}
    cols = list(ob.users_collection)
    made = {}
    for name, keep in groups.items():
        keep_set = set(keep)
        data = ob.data.copy()
        data.name = name
        bm2 = bmesh.new()
        bm2.from_mesh(data)
        dead = [f for f in bm2.faces if f.index not in keep_set]
        if dead:
            bmesh.ops.delete(bm2, geom=dead, context='FACES')
        loose_e = [e for e in bm2.edges if len(e.link_faces) == 0]
        if loose_e:
            bmesh.ops.delete(bm2, geom=loose_e, context='EDGES')
        loose_v = [v for v in bm2.verts if len(v.link_edges) == 0]
        if loose_v:
            bmesh.ops.delete(bm2, geom=loose_v, context='VERTS')
        bm2.to_mesh(data)
        bm2.free()
        new = ob.copy()
        new.name = name
        new.data = data
        for col in cols:
            col.objects.link(new)
        made[name] = new
    bpy.data.objects.remove(ob, do_unlink=True)
    return made


def axis_vector(value):
    if isinstance(value, str):
        table = {'X': (1.0, 0.0, 0.0), 'Y': (0.0, 1.0, 0.0), 'Z': (0.0, 0.0, 1.0)}
        if value.upper() not in table:
            raise ValueError('axis must be X/Y/Z or a vector')
        return Vector(table[value.upper()])
    vec = Vector(value)
    if vec.length < 1e-9:
        raise ValueError('axis vector is zero')
    return vec.normalized()


def add_pivot(name, location, axis, parent=None, *, collection=None, size=0.8,
              range_deg=None):
    '''Create an empty pivot; ``parent`` may be another pivot (serial chain).'''
    if collection is None:
        collection = bpy.context.scene.collection
    axis_vector(axis)
    ob = make_empty(name, location, collection, parent=parent, display='ARROWS', size=size)
    ob['is_pivot'] = True
    ob['axis'] = axis if isinstance(axis, str) else list(axis)
    if range_deg is not None:
        ob['range_deg'] = list(range_deg)
    return ob


def set_pivot_angle(pivot, deg):
    axis = axis_vector(pivot.get('axis', 'X'))
    pivot.rotation_mode = 'QUATERNION'
    pivot.rotation_quaternion = Quaternion(axis, math.radians(float(deg)))


def clear_pivot_rotation(pivot):
    pivot.rotation_mode = 'QUATERNION'
    pivot.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))


def rotation_state(pivot):
    return {'mode': pivot.rotation_mode,
            'euler': pivot.rotation_euler.copy(),
            'quat': pivot.rotation_quaternion.copy(),
            'axis': tuple(pivot.rotation_axis_angle)}


def restore_rotation(pivot, state):
    pivot.rotation_mode = state['mode']
    pivot.rotation_euler = state['euler']
    pivot.rotation_quaternion = state['quat']
    pivot.rotation_axis_angle = tuple(state['axis'])


def descendant_meshes(pivot):
    out = []
    stack = list(pivot.children)
    while stack:
        ob = stack.pop()
        if ob.type == 'MESH':
            out.append(ob)
        stack.extend(ob.children)
    return out


def pivot_path(root, pivot):
    names = []
    cur = pivot
    while cur is not None and cur != root:
        names.append(cur.name)
        cur = cur.parent
    if cur == root:
        names.append(root.name)
    return '/'.join(reversed(names))


def pivot_rotation_matrix(pivot, deg):
    origin = pivot.matrix_world.translation.copy()
    axis = axis_vector(pivot.get('axis', 'X'))
    return Matrix.Translation(origin) @ Matrix.Rotation(math.radians(float(deg)), 4, axis) @ Matrix.Translation(-origin)


def symmetry_error(ob, axis=0):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        vals = [(ev.matrix_world @ v.co)[axis] for v in me.vertices]
    finally:
        ev.to_mesh_clear()
    return abs(min(vals) + max(vals)) if vals else -1.0


def bind_mirror(objects, origin, axis='X', create=False):
    '''Point MIRROR modifiers at one shared origin; returns how many bound.'''
    flags = {'X': (True, False, False), 'Y': (False, True, False), 'Z': (False, False, True)}
    if axis not in flags:
        raise ValueError('axis must be X/Y/Z')
    count = 0
    for ob in objects:
        mod = next((m for m in ob.modifiers if m.type == 'MIRROR'), None)
        if mod is None and create:
            mod = ob.modifiers.new('Mirror_%s' % axis, 'MIRROR')
        if mod is None:
            continue
        mod.use_axis = flags[axis]
        mod.mirror_object = origin
        count += 1
    return count


def setup_mirror_origin(scene, root_name, origin_name, collection_name):
    col = ensure_collection(scene.collection, collection_name)
    root = make_empty(root_name, (0.0, 0.0, 0.0), col, display='CUBE', size=2.2)
    origin = make_empty(origin_name, (0.0, 0.0, 0.0), col, parent=root, size=1.0)
    origin.lock_location = (True, True, True)
    origin.lock_rotation = (True, True, True)
    origin.lock_scale = (True, True, True)
    bpy.context.view_layer.update()
    return root, origin


def remove_duplicate_side(objects, predicate):
    removed = 0
    for ob in list(objects):
        if predicate(ob):
            bpy.data.objects.remove(ob, do_unlink=True)
            removed += 1
    return removed


def lock_materials_to_object_space(materials=None):
    '''Rewire New Geometry Position/Normal to TexCoord Object/Normal.'''
    patched = 0
    for mat in (materials if materials is not None else bpy.data.materials):
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        geo = [n for n in nt.nodes if n.type == 'NEW_GEOMETRY']
        if not geo:
            continue
        if not any(l.from_node in geo and l.from_socket.name in ('Position', 'Normal') for l in nt.links):
            continue
        tc = next((n for n in nt.nodes if n.type == 'TEX_COORD'), None)
        if tc is None:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            tc.location = (geo[0].location.x, geo[0].location.y - 180)
        for link in list(nt.links):
            if link.from_node in geo and link.from_socket.name in ('Position', 'Normal'):
                target = link.to_socket
                key = 'Object' if link.from_socket.name == 'Position' else 'Normal'
                nt.links.remove(link)
                nt.links.new(tc.outputs[key], target)
                patched += 1
    return patched


def route_by(objects, predicate, pivots, collections):
    '''Move and parent by caller predicate; returns assigned/unassigned names.'''
    assigned, unassigned = {}, []
    for ob in objects:
        route = predicate(ob) if ob.type == 'MESH' else None
        if not route:
            unassigned.append(ob.name)
            continue
        col, pivot = route
        move_to_collection(ob, collections[col])
        parent_keep_world(ob, pivots[pivot])
        assigned[pivot] = assigned.get(pivot, 0) + 1
    return {'assigned': assigned, 'unassigned': unassigned}


def _selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    scene = bpy.context.scene
    col = ensure_collection(scene.collection, 'RIG_TEST')
    pivot = make_empty('pivot', (1.0, 2.0, 3.0), col)
    pivot.rotation_euler = (0.3, 0.4, 0.5)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 1.0, 0.0))
    cube = bpy.context.object
    before = cube.matrix_world.copy()
    parent_keep_world(cube, pivot)
    check('parent keeps world', all(abs(cube.matrix_world[i][j] - before[i][j]) < 1e-9 for i in range(4) for j in range(4)))
    root, origin = setup_mirror_origin(scene, 'root', 'mirror0', 'RIG_TEST2')
    check('mirror parent', origin.parent == root)
    check('bind creates', bind_mirror([cube], origin, create=True) == 1)
    check('mirror target', cube.modifiers[-1].mirror_object == origin)
    made = []
    for x in (-3.0, 0.0, 3.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0.0, 0.0))
        made.append(bpy.context.object)
    for ob in made:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = made[1]
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = 'joined'
    parts = split_mesh_by_islands(joined, lambda cx, *_: 'left' if cx < -1 else ('mid' if cx < 1 else 'right'))
    check('island split', len(parts) == 3)
    check('island verts', sum(len(o.data.vertices) for o in parts.values()) == 24)
    ok = sum(1 for _, v in checks if v)
    for name, v in checks:
        if not v:
            print('  FAIL', name)
    print('self-test: %d/%d pass' % (ok, len(checks)))
    return ok == len(checks)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)