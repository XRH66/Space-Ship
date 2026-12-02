# -*- coding: utf-8 -*-
"""Parity: boolops.py against modules/ship_kit.py booleans and cuts (read-only).

Boolean output is compared as a solid, not as a vertex list: same volume, same
triangle count, same closed-ness, and the same set of vertex positions (sorted,
rounded).  Vertex *order* after an exact boolean is not something either side
promises, and asserting it would make the test brittle without testing anything
a downstream consumer relies on.

  blender -b --factory-startup --python test_boolops.py
"""
import bmesh
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import bpy  # noqa: E402
import ship_kit as K  # noqa: E402
import meshbuild as M  # noqa: E402
import build_bpy as B  # noqa: E402
import boolops as O  # noqa: E402

R = Result('boolops')

mats_list = K.ensure_mats()
MATS = {i: m for i, m in enumerate(mats_list)}
col_a = bpy.data.collections.new('BOOL_SRC')
col_b = bpy.data.collections.new('BOOL_NEW')
for c in (col_a, col_b):
    bpy.context.scene.collection.children.link(c)


def facts(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    vol = bm.calc_volume(signed=True)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    co = sorted(tuple(round(c, 5) for c in v.co) for v in bm.verts)
    bm.free()
    return {'vol': vol, 'nonman': nonman, 'co': co, 'polys': len(ob.data.polygons),
            'verts': len(ob.data.vertices)}


def compare(tag, a, b):
    fa, fb = facts(a), facts(b)
    R.expect(tag + '/volume', 'imported', abs(fa['vol'] - fb['vol']) < 1e-5,
             '%.8f vs %.8f' % (fa['vol'], fb['vol']),
             max_diff=abs(fa['vol'] - fb['vol']))
    R.expect(tag + '/polys', 'imported', fa['polys'] == fb['polys'], '%d vs %d' % (fa['polys'], fb['polys']),
             compared=fa['polys'])
    R.expect(tag + '/closed', 'imported', fa['nonman'] == fb['nonman'], '%d vs %d' % (fa['nonman'], fb['nonman']))
    R.expect(tag + '/coords', 'imported', fa['co'] == fb['co'],
             '%d vs %d verts' % (len(fa['co']), len(fb['co'])), compared=len(fa['co']))


def cube(tag, x0, x1, y0=0.0, y1=1.0, z0=0.0, z1=1.0):
    sa, sb = K.SB(), M.Collector()
    K.box(sa, x0, x1, y0, y1, z0, z1, 0)
    M.box(sb, x0, x1, y0, y1, z0, z1, 0)
    a = K.finish(tag + '_SRC', sa, col_a)
    b = B.finish(tag + '_NEW', sb, col_b, MATS)
    return a, b


# ---------------------------------------------------------------- union
a1, b1 = cube('U1', 0.0, 2.0)
a2, b2 = cube('U2', 1.0, 3.0)
a3, b3 = cube('U3', 2.0, 4.0)
ua = K.union_objects([a1, a2, a3], 'UNION_SRC')
ub = O.union([b1, b2, b3], 'UNION_NEW')
compare('union', ua, ub)

# ---------------------------------------------------------------- cut
a4, b4 = cube('C1', 0.0, 2.0)
a5, b5 = cube('C2', 1.0, 3.0)
K.cut(a4, a5)
O.cut(b4, b5)
compare('cut', a4, b4)
R.expect('cut/removed_cutter', 'imported',
         bpy.data.objects.get('C2_NEW') is None and bpy.data.objects.get('C2_SRC') is None)

# ---------------------------------------------------------------- intersect
a6, b6 = cube('I1', 0.0, 2.0)
a7, b7 = cube('I2', 1.0, 3.0)
K.intersect_obj(a6, a7, remove_prism=True)
O.intersect(b6, b7, remove_other=True)
compare('intersect', a6, b6)

# ---------------------------------------------------------------- plane cuts
planes = [((0.0, 0.0, 0.5), (0.0, 0.0, 1.0)),
          ((0.5, 0.0, 0.0), (1.0, 0.0, 0.0)),
          ((0.0, 0.5, 0.5), (0.0, 0.7071067811865476, 0.7071067811865476))]
a8, b8 = cube('P1', 0.0, 1.0)
for co, no in planes:
    K.chamfer_plane(a8, co, no)
    O.chamfer_plane(b8, co, no)
compare('chamfer_plane_seq', a8, b8)

a9, b9 = cube('P2', 0.0, 1.0)
K.polytope_from_planes(a9, planes[:2])
O.polytope_from_planes(b9, planes[:2])
compare('polytope', a9, b9)

# ---------------------------------------------------------------- silhouette clip
a10, b10 = cube('S1', 0.0, 1.0, -0.5, 1.5)
tri = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
K.clip_to_poly_x(a10, tri, -2.0, 2.0, col_a)
O.clip_to_silhouette(b10, tri, 'x', -2.0, 2.0, col_b)
compare('silhouette_clip', a10, b10)

# ---------------------------------------------------------------- volume sanity
R.expect('clip/lost_corner', 'imported', facts(b10)['vol'] < 1.0 - 1e-6, '%.4f' % facts(b10)['vol'])

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)