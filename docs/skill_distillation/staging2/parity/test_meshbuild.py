# -*- coding: utf-8 -*-
"""Parity: meshbuild.py against modules/ship_kit.py (imported read-only).

Two tolerances are used and the reason is stated per case:

* 0    -- both sides are pure Python floats (box, prism, lathe).
* 1e-5 -- the original route passes coordinates through mathutils, which is
          single precision; the staged pure-Python route is double.  A
          micrometre on a metre is the expected difference, not a bug.

Faces are compared as index lists, so a difference in vertex emission order is
also caught.

  blender -b --factory-startup --python test_meshbuild.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402
import meshbuild as M  # noqa: E402
import build_bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

R = Result('meshbuild')


def rows(m4):
    return [m4[r][c] for r in range(4) for c in range(4)]


def pair(tag, a, b, tol):
    """Compare two collectors: vertices in order, faces, slots."""
    R.points(tag + '/verts', 'imported', a.v, b.v, tol, '%d vs %d' % (len(a.v), len(b.v)))
    fa = [(list(f), s) for f, s in zip(a.f, a.fm)]
    fb = [(list(f), s) for f, s in zip(b.f, b.fm)]
    R.expect(tag + '/faces', 'imported', fa == fb,
             'faces %d vs %d' % (len(fa), len(fb)), compared=len(fa))


# ---------------------------------------------------------------- SB / Collector
faces = [
    ([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0)], 0),
    ([(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 0.0)], 1),
    ([(0.0, 0.0, 1.0), (1.0, 0.0, 1.0), (1.0, 1.0, 1.0), (0.0, 1.0, 1.0)], 2),
    ([(0.0, 0.0, 0.0), (0.0000001, 0.0, 0.0), (1.0, 0.0, 0.0)], 0),
]
ka, mb = K.SB(), M.Collector()
for pts, slot in faces:
    ka.face(pts, slot)
    mb.face(pts, slot)
pair('collector', ka, mb, 0.0)
R.expect('collector/count', 'imported', len(ka.v) == len(mb.v) and len(ka.f) == len(mb.f),
         '%r vs %r' % (ka.stats() if hasattr(ka, 'stats') else (len(ka.v), len(ka.f)), mb.stats()))

kt, mt = K.SB(), M.Collector()
quad = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 0.0, 2.0), (0.0, 0.0, 2.0)]
kt.tri_cap(quad, 0, 'xz')
mt.tri_cap(quad, 0, 'xz')
pair('tri_cap', kt, mt, 0.0)

# ---------------------------------------------------------------- boxes
for i, args in enumerate([(0, 1, 0, 2, 0, 3), (-1, 1, -2, 2, -3, 0), (0, 0.1, 0, 0.1, 0, 0.1)]):
    ka, mb = K.SB(), M.Collector()
    K.box(ka, *args, 0)
    M.box(mb, *args, 0)
    pair('box/%d' % i, ka, mb, 0.0)

m_id = Matrix.Identity(4)
m_tr = Matrix.Translation((1.5, -2.0, 0.5))
m_rot = Matrix.Rotation(math.pi / 6.0, 4, 'Z') @ Matrix.Translation((0.5, 0.25, -1.0))
for i, m4 in enumerate((m_id, m_tr, m_rot)):
    ka, mb = K.SB(), M.Collector()
    K.lbox(ka, 0, 1, 0, 2, 0, 1, 0, m4)
    M.box_local(mb, rows(m4), 0, 1, 0, 2, 0, 1, 0)
    pair('box_local/%d' % i, ka, mb, 1e-5)

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)