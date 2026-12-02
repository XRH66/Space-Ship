# -*- coding: utf-8 -*-
"""boolops.py -- destructive booleans and half-space plane cuts (bpy).

Two things live here, both destructive (they edit the object in place):

* **booleans** -- ``union`` / ``cut`` / ``intersect``.  Exact solver, then a
  degenerate-edge dissolve and a normal recalc; the cutter is removed by
  default, which is what you want when it was a scratch object.
* **plane cuts** -- ``chamfer_plane`` cuts an object with a half-space and
  closes the hole, so the new face is *exactly* planar.  ``polytope_from_planes``
  is just the loop.  This is the reliable way to make a slanted end cap: lofting
  per-station gives non-planar quads, a half-space cut cannot.

``clip_to_silhouette`` intersects an object with a silhouette prism built from
a 2-D loop, i.e. the 'front view decides the outline, side view decides the
depth' workflow.

Run inside Blender:
  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python boolops.py -- --selftest
"""
import bmesh
import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_bpy  # noqa: E402

__all__ = [
    "clean", "union", "cut", "intersect", "chamfer_plane", "polytope_from_planes",
    "clip_to_silhouette",
]


def clean(ob, dist=2e-4):
    """Dissolve degenerate edges and recalculate normals in place."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def _apply(ob, mod):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)


def _boolean(target, other, op, name):
    md = target.modifiers.new(name, 'BOOLEAN')
    md.operation = op
    md.solver = 'EXACT'
    md.object = other
    _apply(target, md)


def union(objs, name):
    """Union a list of objects into the first one, rename it, return it."""
    if not objs:
        raise ValueError('union needs at least one object')
    base = objs[0]
    for o in objs[1:]:
        _boolean(base, o, 'UNION', 'U')
        bpy.data.objects.remove(o, do_unlink=True)
    base.name = name
    base.data.name = name
    return clean(base)


def cut(ob, cutter, remove_cutter=True):
    """Difference; the cutter is deleted by default."""
    _boolean(ob, cutter, 'DIFFERENCE', 'CUT')
    if remove_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return clean(ob)


def intersect(ob, other, remove_other=False):
    """Intersection, the primitive behind silhouette clipping."""
    _boolean(ob, other, 'INTERSECT', 'CLIP')
    if remove_other:
        bpy.data.objects.remove(other, do_unlink=True)
    return clean(ob)


def chamfer_plane(ob, co, no):
    """Cut ``ob`` with a half-space and close the hole, so the cut is planar.

    ``clear_outer=True`` keeps the side opposite the normal, so the plane's
    normal points *out* of the material that survives.
    """
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=1e-6,
        plane_co=co,
        plane_no=no,
        clear_outer=True,
    )
    edges = [ed for ed in bm.edges if len(ed.link_faces) == 1]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def polytope_from_planes(ob, planes):
    """Apply a sequence of half-space cuts (constant section + plane cuts)."""
    for co, no in planes:
        chamfer_plane(ob, co, no)
    return clean(ob)


def _scratch_material():
    m = bpy.data.materials.get('_CLIP_SCRATCH')
    if m is None:
        m = bpy.data.materials.new('_CLIP_SCRATCH')
    return m


def clip_to_silhouette(ob, loop2d, axis, a0, a1, collection, bevel=0.0):
    """Intersect ``ob`` with a prism built from ``loop2d`` along ``axis``."""
    mat = _scratch_material()
    prism_ob = build_bpy.extrude('_CLIP_PRISM', collection, loop2d, axis, a0, a1, 0,
                                 {0: mat}, bevel=bevel, seal=True)
    return intersect(ob, prism_ob, remove_other=True)


def _volume(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    v = bm.calc_volume(signed=True)
    bm.free()
    return v


def _selftest():
    ok = 0
    bad = []

    def check(name, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  ok   %s %s' % (name, detail))
        else:
            bad.append(name)
            print('  FAIL %s %s' % (name, detail))

    from mathutils import Matrix, Vector
    from meshbuild import Collector, box

    col = bpy.data.collections.new('BOOL_TEST_COL')
    bpy.context.scene.collection.children.link(col)
    mat = bpy.data.materials.new('BOOL_TEST_MAT')
    mats = {0: mat}

    def make(name, x0, x1):
        e = Collector()
        box(e, x0, x1, 0.0, 1.0, 0.0, 1.0, 0)
        return build_bpy.finish(name, e, col, mats)

    a = make('BOOL_A', 0.0, 2.0)
    b = make('BOOL_B', 1.0, 3.0)
    u = union([a, b], 'BOOL_UNION')
    check('union volume', abs(_volume(u) - 3.0) < 1e-4, '%.6f' % _volume(u))
    check('union renamed', u.name == 'BOOL_UNION')

    a2 = make('BOOL_A2', 0.0, 2.0)
    b2 = make('BOOL_B2', 1.0, 3.0)
    d = cut(a2, b2)
    check('cut volume', abs(_volume(d) - 1.0) < 1e-4, '%.6f' % _volume(d))
    check('cut removes cutter', bpy.data.objects.get('BOOL_B2') is None)

    a3 = make('BOOL_A3', 0.0, 2.0)
    b3 = make('BOOL_B3', 1.0, 3.0)
    i = intersect(a3, b3, remove_other=True)
    check('intersect volume', abs(_volume(i) - 1.0) < 1e-4, '%.6f' % _volume(i))
    check('intersect removes other', bpy.data.objects.get('BOOL_B3') is None)

    c = make('BOOL_CUBE', 0.0, 1.0)
    c.data.transform(Matrix.Identity(4))
    chamfer_plane(c, (0.0, 0.0, 0.5), (0.0, 0.0, 1.0))
    zmax = max(v.co.z for v in c.data.vertices)
    check('plane cut z', abs(zmax - 0.5) < 1e-6, '%.6f' % zmax)
    top = [p for p in c.data.polygons
           if all(abs(c.data.vertices[k].co.z - 0.5) < 1e-6 for k in p.vertices)]
    planar = True
    for p in top:
        for k in p.vertices:
            delta = (c.data.vertices[k].co - Vector((0.0, 0.0, 0.5))).dot(p.normal)
            if abs(delta) > 1e-6:
                planar = False
    check('plane cut face planar', bool(top) and planar, '%d faces' % len(top))

    d1 = make('BOOL_P1', 0.0, 1.0)
    d2 = make('BOOL_P2', 0.0, 1.0)
    planes = [((0.0, 0.0, 0.5), (0.0, 0.0, 1.0)), ((0.5, 0.0, 0.0), (1.0, 0.0, 0.0))]
    for co, no in planes:
        chamfer_plane(d1, co, no)
    polytope_from_planes(d2, planes)
    v1 = sorted(tuple(round(c, 5) for c in v.co) for v in d1.data.vertices)
    v2 = sorted(tuple(round(c, 5) for c in v.co) for v in d2.data.vertices)
    check('polytope matches loop', v1 == v2, '%d vs %d' % (len(v1), len(v2)))
    check('polytope volume', abs(_volume(d2) - 0.25) < 1e-4, '%.6f' % _volume(d2))

    s = make('BOOL_SIL', 0.0, 1.0)
    before = _volume(s)
    clip_to_silhouette(s, [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], 'y', -0.5, 1.5, col)
    check('silhouette clip shrinks', _volume(s) < before - 1e-6, '%.6f -> %.6f' % (before, _volume(s)))
    check('silhouette clip keeps material', len(s.data.materials) == 1)

    total = ok + len(bad)
    print('[self-test] boolops: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        p, f = _selftest()
        sys.exit(0 if f == 0 else 1)
    print(__doc__)