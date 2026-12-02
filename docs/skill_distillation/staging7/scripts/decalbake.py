# -*- coding: utf-8 -*-
'''decalbake.py -- bake a MIRROR modifier into a readable rotated copy.

A mirror modifier produces a true reflection, so a mark that is readable on
the source side becomes reversed on the mirror side.  The fix is geometric:
duplicate the source geometry, rotate the copy 180 degrees about the mirror
normal through the shared centre, and remove the modifier.  This is not a
texture flip; it changes the mesh, so the caller supplies the expected counts
and side ranges that prove the bake did what it claims.

Run ``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python decalbake.py -- --selftest``.
'''
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def _axis_index(axis):
    if axis not in ('X', 'Y', 'Z'):
        raise ValueError('axis must be X/Y/Z')
    return 'XYZ'.index(axis)


def _auto_center(ob, axis, mod):
    idx = _axis_index(axis)
    others = [i for i in range(3) if i != idx]
    cos = [v.co for v in ob.data.vertices]
    center = [0.0, 0.0, 0.0]
    for i in others:
        vals = [c[i] for c in cos]
        center[i] = 0.5 * (min(vals) + max(vals))
    mirrored = [i for i, on in enumerate(mod.use_axis) if on]
    if len(mirrored) == 1:
        local = ob.matrix_world.inverted() @ mod.mirror_object.matrix_world.translation
        center[mirrored[0]] = local[mirrored[0]]
    return tuple(center)


def _islands(mesh):
    n = len(mesh.vertices)
    adj = [[] for _ in range(n)]
    for edge in mesh.edges:
        a, b = edge.vertices
        adj[a].append(b)
        adj[b].append(a)
    seen = [False] * n
    out = []
    for i in range(n):
        if seen[i]:
            continue
        stack = [i]
        seen[i] = True
        comp = []
        while stack:
            v = stack.pop()
            comp.append(v)
            for w in adj[v]:
                if not seen[w]:
                    seen[w] = True
                    stack.append(w)
        out.append([mesh.vertices[k].co.copy() for k in comp])
    return out


def bake_mirror_rotation(ob, *, axis, center=None, expected=None):
    '''Bake one MIRROR modifier into a 180-degree rotation about ``axis``.

    ``center`` defaults to the bbox midpoint on the two axes normal to
    ``axis``, with zero on the axis itself (the shared mirror plane).
    ``expected`` may carry keys: ``name``, ``mirror_object``, ``pre_range``
    (axis index, lo, hi), ``baked_verts``, ``baked_faces``, ``side_axis``,
    ``side_sign``, ``island_sizes``, ``island_ranges``, ``outer_axis``,
    ``outer_max``, ``outer_sign`` and ``outer_nx_min``.
    '''
    if ob is None or ob.type != 'MESH':
        raise TypeError('bake_mirror_rotation needs a mesh object')
    exp = dict(expected or {})
    if exp.get('name') and ob.name != exp['name']:
        raise ValueError('object name %r != %r' % (ob.name, exp['name']))
    me = ob.data
    if me.users != 1:
        raise ValueError('mesh data users=%d, expected 1' % me.users)
    mirrors = [m for m in ob.modifiers if m.type == 'MIRROR']
    if len(mirrors) != 1:
        raise ValueError('expected exactly one MIRROR modifier, found %d' % len(mirrors))
    mod = mirrors[0]
    if mod.mirror_object is None:
        raise ValueError('MIRROR modifier has no mirror_object')
    if exp.get('mirror_object') and mod.mirror_object.name != exp['mirror_object']:
        raise ValueError('mirror_object %r != %r' % (mod.mirror_object.name, exp['mirror_object']))
    idx = _axis_index(axis)
    if exp.get('pre_range') is not None:
        ax, lo, hi = exp['pre_range']
        vals = [v.co[int(ax)] for v in me.vertices]
        if min(vals) < float(lo) - 1e-6 or max(vals) > float(hi) + 1e-6:
            raise ValueError('pre-bake range %.6f..%.6f outside %.3f..%.3f' % (min(vals), max(vals), lo, hi))
    if center is None:
        center = _auto_center(ob, axis, mod)
    nv0, nf0 = len(me.vertices), len(me.polygons)
    bm = bmesh.new()
    bm.from_mesh(me)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    ret = bmesh.ops.duplicate(bm, geom=geom)
    dup_verts = [g for g in ret.get('geom', []) if isinstance(g, bmesh.types.BMVert)]
    if len(dup_verts) != nv0:
        bm.free()
        raise ValueError('duplicate produced %d verts, expected %d' % (len(dup_verts), nv0))
    c = Vector(center)
    rot = Matrix.Translation(c) @ Matrix.Rotation(math.pi, 4, axis) @ Matrix.Translation(-c)
    bmesh.ops.transform(bm, matrix=rot, verts=dup_verts)
    bm.to_mesh(me)
    bm.free()
    ob.modifiers.remove(mod)
    me.validate()
    me.update()
    if len(me.vertices) != nv0 * 2 or len(me.polygons) != nf0 * 2:
        raise ValueError('baked counts %d/%d, expected %d/%d' % (len(me.vertices), len(me.polygons), nv0 * 2, nf0 * 2))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    em = ev.to_mesh()
    try:
        if exp.get('baked_verts') is not None and len(em.vertices) != int(exp['baked_verts']):
            raise ValueError('evaluated verts %d != %d' % (len(em.vertices), exp['baked_verts']))
        if exp.get('baked_faces') is not None and len(em.polygons) != int(exp['baked_faces']):
            raise ValueError('evaluated faces %d != %d' % (len(em.polygons), exp['baked_faces']))
        islands = _islands(em)
        side_axis = int(exp.get('side_axis', idx))
        side_sign = float(exp.get('side_sign', 1.0))
        side = [isl for isl in islands if (sum(p[side_axis] for p in isl) / len(isl)) * side_sign > 0]
        if exp.get('island_sizes') is not None:
            sizes = sorted(len(isl) for isl in side)
            want = sorted(int(x) for x in exp['island_sizes'])
            if sizes != want:
                raise ValueError('side island sizes %r != %r' % (sizes, want))
        if exp.get('island_ranges') is not None:
            side = sorted(side, key=len)
            for isl, (ax, lo, hi) in zip(side, exp['island_ranges']):
                vals = [p[int(ax)] for p in isl]
                if min(vals) < float(lo) - 1e-3 or max(vals) > float(hi) + 1e-3:
                    raise ValueError('island range %.4f..%.4f outside %.3f..%.3f' % (min(vals), max(vals), lo, hi))
        outer_axis = exp.get('outer_axis')
        if outer_axis is not None:
            outer_axis = int(outer_axis)
            limit = float(exp['outer_max'])
            sign = float(exp.get('outer_sign', 1.0))
            faces = [p for p in em.polygons
                     if all(em.vertices[i].co[outer_axis] * sign >= limit * sign for i in p.vertices)]
            if not faces:
                raise ValueError('no outer faces at %.4f' % limit)
            bad = sum(1 for p in faces if p.normal[outer_axis] * sign < float(exp.get('outer_nx_min', 0.9)))
            if bad:
                raise ValueError('%d/%d outer faces point the wrong way' % (bad, len(faces)))
        bbox = ([min(v.co[i] for v in em.vertices) for i in range(3)],
                [max(v.co[i] for v in em.vertices) for i in range(3)])
        ev_verts, ev_faces = len(em.vertices), len(em.polygons)
        side_sizes = sorted(len(isl) for isl in side)
    finally:
        ev.to_mesh_clear()
    return {
        'ok': True,
        'object': ob.name,
        'axis': axis,
        'center': [round(float(x), 6) for x in center],
        'verts': len(me.vertices),
        'faces': len(me.polygons),
        'evaluated_verts': ev_verts,
        'evaluated_faces': ev_faces,
        'side_islands': side_sizes,
        'bbox_local': [[round(float(x), 6) for x in bbox[0]], [round(float(x), 6) for x in bbox[1]]],
        'modifiers': [m.name for m in ob.modifiers],
    }


def _selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    origin = bpy.data.objects.new('mirror0', None)
    bpy.context.scene.collection.objects.link(origin)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 0.0, 0.0))
    ob = bpy.context.object
    ob.name = 'mirrored'
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    md = ob.modifiers.new('Mirror_X', 'MIRROR')
    md.use_axis = (True, False, False)
    md.mirror_object = origin
    res = bake_mirror_rotation(ob, axis='Z', center=(0.0, 0.0, 0.0),
                               expected={'baked_verts': 16, 'baked_faces': 12,
                                         'side_axis': 0, 'side_sign': 1.0,
                                         'island_sizes': [8]})
    check('baked counts', res['verts'] == 16 and res['faces'] == 12)
    check('side island', res['side_islands'] == [8])
    check('modifier gone', res['modifiers'] == [])
    check('bbox centred', res['bbox_local'][0][0] < -2.0 and res['bbox_local'][1][0] > 2.0)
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