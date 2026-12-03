# -*- coding: utf-8 -*-
"""meshquery.py -- BVH queries on world-space geometry: raycast frames, overlaps.

Two queries that keep placement honest:

* ``raycast_frame`` -- drop a ray onto the real surface and get a frame whose Z
  is the hit normal.  Use it instead of extrapolating a position from the
  section maths: the surface you hit is the one that will be rendered.
* ``overlap_pairs`` -- mesh-level intersection counts between two object sets.
  Bounding boxes are useless for parts that wrap each other, so this goes
  through a BVH per object and reports how many triangle pairs actually cross.

``build_bvh`` transforms by ``matrix_world`` first, so a query answers in world
space; a raycast on a parented/rotated object therefore hits where it looks
like it hits.

``raycast_frame`` returns 16 floats (row-major) or ``None``.  Convert with
``build_bpy.matrix_from`` when a ``Matrix`` is needed.

Run inside Blender:
  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python meshquery.py -- --selftest
"""
import bmesh
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

__all__ = ['build_bvh', 'overlap_pairs', 'raycast_frame']


def build_bvh(ob):
    """BVH from the object's current world-space, triangulated mesh."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def overlap_pairs(objs_a, objs_b):
    """Mesh-level overlaps between two object lists.

    Returns ``[(name_a, name_b, n_triangle_pairs), ...]`` keeping only pairs
    that actually intersect.  An object is never tested against itself.
    """
    bvhs_a = [(ob.name, build_bvh(ob)) for ob in objs_a
              if ob.type == 'MESH' and len(ob.data.polygons) > 0]
    bvhs_b = [(ob.name, build_bvh(ob)) for ob in objs_b
              if ob.type == 'MESH' and len(ob.data.polygons) > 0]
    hits = []
    for na, ba in bvhs_a:
        for nb, bb in bvhs_b:
            if na == nb:
                continue
            ov = ba.overlap(bb)
            if ov:
                hits.append((na, nb, len(ov)))
    return hits


def raycast_frame(bvh, origin, direction, x_hint=(0.0, 1.0, 0.0), max_dist=10.0, sink=0.0):
    """Frame sitting on the first surface hit along ``direction``.

    Z is the hit normal, X is ``x_hint`` projected onto the tangent plane (with
    a fallback to +X when the hint is nearly parallel to the normal), Y = Z x X.
    The origin is pushed ``sink`` along -Z so a part never sits exactly on the
    surface it is mounted to.
    """
    d = Vector(direction).normalized()
    loc, nor, idx, dist = bvh.ray_cast(Vector(origin), d, max_dist)
    if loc is None:
        return None
    Z = nor.normalized()
    xh = Vector(x_hint)
    if abs(Z.dot(xh.normalized())) > 0.98:
        xh = Vector((1.0, 0.0, 0.0))
    X = (xh - Z * xh.dot(Z)).normalized()
    Y = Z.cross(X).normalized()
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = loc - Z * sink
    return (m[0][0], m[0][1], m[0][2], m[0][3],
            m[1][0], m[1][1], m[1][2], m[1][3],
            m[2][0], m[2][1], m[2][2], m[2][3],
            m[3][0], m[3][1], m[3][2], m[3][3])


def _selftest():
    import bpy
    from meshbuild import Collector, box
    import build_bpy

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

    col = bpy.data.collections.new('MQ_TEST_COL')
    bpy.context.scene.collection.children.link(col)
    mat = bpy.data.materials.new('MQ_TEST_MAT')
    mats = {0: mat}

    e = Collector()
    e.face([(-1.0, -1.0, 0.0), (1.0, -1.0, 0.0), (1.0, 1.0, 0.0), (-1.0, 1.0, 0.0)], 0)
    plane = build_bpy.finish('MQ_PLANE', e, col, mats, seal=True)
    bvh = build_bvh(plane)

    m = raycast_frame(bvh, (0.0, 0.0, 1.0), (0.0, 0.0, -1.0))
    check('ray hits', m is not None)
    X = (m[0], m[4], m[8])
    Y = (m[1], m[5], m[9])
    Z = (m[2], m[6], m[10])
    T = (m[3], m[7], m[11])
    check('ray hit point', abs(T[0]) < 1e-6 and abs(T[1]) < 1e-6 and abs(T[2]) < 1e-6, str(T))
    check('ray normal axis', abs(abs(Z[2]) - 1.0) < 1e-6, str(Z))
    check('ray frame orthonormal',
          abs(X[0] * Y[0] + X[1] * Y[1] + X[2] * Y[2]) < 1e-6
          and abs(X[0] * Z[0] + X[1] * Z[1] + X[2] * Z[2]) < 1e-6
          and abs(sum(c * c for c in X) - 1.0) < 1e-6
          and abs(sum(c * c for c in Y) - 1.0) < 1e-6)
    check('ray frame last row', m[12:16] == (0.0, 0.0, 0.0, 1.0), str(m[12:16]))

    ms = raycast_frame(bvh, (0.0, 0.0, 1.0), (0.0, 0.0, -1.0), sink=0.01)
    check('sink moves along -Z', abs(ms[3]) < 1e-6 and abs(ms[7]) < 1e-6
          and abs(ms[11] + Z[2] * 0.01) < 1e-5, str((ms[3], ms[7], ms[11])))

    mh = raycast_frame(bvh, (0.0, 0.0, 1.0), (0.0, 0.0, -1.0), x_hint=(0.0, 0.0, 1.0))
    Xh = (mh[0], mh[4], mh[8])
    check('parallel hint falls back', abs(abs(Xh[0]) - 1.0) < 1e-6, str(Xh))

    check('ray misses', raycast_frame(bvh, (5.0, 5.0, 1.0), (0.0, 0.0, -1.0)) is None)
    check('ray max_dist', raycast_frame(bvh, (0.0, 0.0, 1.0), (0.0, 0.0, -1.0), max_dist=0.5) is None)

    ea = Collector()
    box(ea, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0)
    a = build_bpy.finish('MQ_A', ea, col, mats)
    eb = Collector()
    box(eb, 0.5, 1.5, 0.0, 1.0, 0.0, 1.0, 0)
    b = build_bpy.finish('MQ_B', eb, col, mats)
    ec = Collector()
    box(ec, 5.0, 6.0, 0.0, 1.0, 0.0, 1.0, 0)
    c = build_bpy.finish('MQ_C', ec, col, mats)

    pairs = overlap_pairs([a], [b])
    check('overlap found', len(pairs) == 1 and pairs[0][2] > 0, str(pairs))
    check('overlap names', pairs[0][0] == 'MQ_A' and pairs[0][1] == 'MQ_B')
    check('no overlap far', overlap_pairs([a], [c]) == [])
    check('self skipped', overlap_pairs([a], [a]) == [])
    check('mesh only', overlap_pairs([a], [bpy.data.objects.get('MQ_A')]) == [])
    both = overlap_pairs([a, c], [b])
    check('mixed list', len(both) == 1 and both[0][0] == 'MQ_A', str(both))

    total = ok + len(bad)
    print('[self-test] meshquery: %d/%d pass' % (ok, total))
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